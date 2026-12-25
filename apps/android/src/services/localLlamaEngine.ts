import {initLlama, type LlamaContext} from 'llama.rn';

export type PrimMessageContent = string | Array<
  | {type: 'text'; text: string}
  | {type: 'image_url'; image_url: {url: string}}
>;
export type PrimChatMessage = {role: 'system' | 'user' | 'assistant'; content: PrimMessageContent};
export type EngineStatus = 'unloaded' | 'loading' | 'ready' | 'generating' | 'error';

class LocalLlamaEngine {
  private context: LlamaContext | null = null;
  private modelPath: string | null = null;
  private projectorPath: string | null = null;
  private visionEnabled = false;
  private status: EngineStatus = 'unloaded';
  private operation: Promise<unknown> | null = null;
  private stopRequested = false;
  private generationSequence = 0;
  private activeGeneration: number | null = null;

  getStatus(): EngineStatus { return this.status; }
  getLoadedModelPath(): string | null { return this.modelPath; }
  isVisionReady(): boolean { return !!this.context && !!this.projectorPath && this.visionEnabled; }

  async load(modelPath: string, projectorPath: string | null = null): Promise<void> {
    if (!modelPath.toLowerCase().endsWith('.gguf')) throw new Error('Choose a GGUF model file.');
    const normalizedPath = modelPath.startsWith('file://') ? modelPath : `file://${modelPath}`;
    const normalizedProjector = projectorPath ? (projectorPath.startsWith('file://') ? projectorPath : `file://${projectorPath}`) : null;
    if (this.context && this.modelPath === normalizedPath && this.projectorPath === normalizedProjector) return;
    if (this.operation) await this.operation;
    this.status = 'loading';
    const work = (async () => {
      if (this.context) await this.unload();
      const ctx = await initLlama({
        model: modelPath.startsWith('file://') ? modelPath : `file://${modelPath}`,
        n_ctx: 2048,
        n_batch: 256,
        n_threads: 4,
        n_gpu_layers: 0,
        use_mmap: true,
        ctx_shift: normalizedProjector ? false : true,
      });
      this.context = ctx;
      this.modelPath = normalizedPath;
      this.projectorPath = null;
      this.visionEnabled = false;
      try {
        if (normalizedProjector) {
          const multimodal = ctx as LlamaContext & {
            initMultimodal?: (options: {path: string; use_gpu?: boolean}) => Promise<boolean>;
            isMultimodalEnabled?: () => Promise<boolean>;
            getMultimodalSupport?: () => Promise<{vision: boolean; audio: boolean}>;
          };
          if (!multimodal.initMultimodal || !multimodal.isMultimodalEnabled || !multimodal.getMultimodalSupport) {
            throw new Error('This llama.rn build does not expose the required multimodal capability checks.');
          }
          const initialized = await multimodal.initMultimodal({path: normalizedProjector, use_gpu: false});
          if (!initialized) throw new Error('Vision projector initialization failed. Check that it matches the selected GGUF model.');
          const enabled = await multimodal.isMultimodalEnabled();
          const support = await multimodal.getMultimodalSupport();
          if (!enabled || !support.vision) {
            throw new Error('The projector initialized, but this model/runtime does not report image-vision support. Check the model and matching mmproj file.');
          }
          this.projectorPath = normalizedProjector;
          this.visionEnabled = true;
        }
        this.status = 'ready';
      } catch (error) {
        this.context = null;
        this.modelPath = null;
        this.projectorPath = null;
        this.visionEnabled = false;
        const failedMultimodal = ctx as LlamaContext & {releaseMultimodal?: () => Promise<void>};
        if (failedMultimodal.releaseMultimodal) await failedMultimodal.releaseMultimodal().catch(() => {});
        await ctx.release().catch(() => {});
        throw error;
      }
    })();
    this.operation = work;
    try { await work; }
    catch (error) { this.status = 'error'; throw error; }
    finally { this.operation = null; }
  }

  async generate(
    messages: PrimChatMessage[],
    onToken: (text: string) => void,
    options: {temperature: number; topP: number; maxTokens: number},
  ): Promise<string> {
    const ctx = this.context;
    if (!ctx) throw new Error('Import and load a GGUF model in Settings first.');
    if (this.status === 'generating') throw new Error('PRIM is already generating a response.');
    const generation = ++this.generationSequence;
    this.activeGeneration = generation;
    this.stopRequested = false;
    this.status = 'generating';
    let accumulated = '';
    try {
      const containsImage = messages.some(message =>
        Array.isArray(message.content) && message.content.some(part => part.type === 'image_url'),
      );
      if (containsImage && !this.isVisionReady()) {
        throw new Error('Image questions require a compatible vision GGUF model and its matching mmproj projector. Import both in Settings, then load them together.');
      }
      const multimodalContext = ctx as LlamaContext & {
        completion: (params: any, callback: (data: {token?: string; content?: string}) => void) => Promise<{text?: string}>;
      };
      const result = await multimodalContext.completion(
        {messages, n_predict: options.maxTokens, temperature: options.temperature, top_p: options.topP},
        (data: {token?: string; content?: string}) => {
          if (this.stopRequested || this.activeGeneration !== generation) return;
          const delta = data.content ?? data.token ?? '';
          if (delta) { accumulated += delta; onToken(delta); }
        },
      );
      return (this.stopRequested ? accumulated : (result?.text || accumulated)).trim();
    } catch (error) {
      if (this.stopRequested) return accumulated.trim();
      throw error;
    } finally {
      if (this.activeGeneration === generation) this.activeGeneration = null;
      this.status = this.context ? 'ready' : 'unloaded';
    }
  }

  async stop(): Promise<void> {
    this.stopRequested = true;
    const ctx = this.context;
    if (ctx && this.status === 'generating') {
      await ctx.stopCompletion();
    }
  }

  async unload(): Promise<void> {
    const ctx = this.context;
    if (!ctx) { this.status = 'unloaded'; return; }
    if (this.status === 'generating') await this.stop();
    this.context = null;
    this.modelPath = null;
    this.projectorPath = null;
    this.visionEnabled = false;
    this.status = 'unloaded';
    const multimodal = ctx as LlamaContext & {releaseMultimodal?: () => Promise<void>};
    if (multimodal.releaseMultimodal) await multimodal.releaseMultimodal().catch(() => {});
    await ctx.release();
  }
}

export const localLlamaEngine = new LocalLlamaEngine();
