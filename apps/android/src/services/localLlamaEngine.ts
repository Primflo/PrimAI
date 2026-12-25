import {initLlama, type LlamaContext} from 'llama.rn';

export type PrimChatMessage = {role: 'system' | 'user' | 'assistant'; content: string};
export type EngineStatus = 'unloaded' | 'loading' | 'ready' | 'generating' | 'error';

class LocalLlamaEngine {
  private context: LlamaContext | null = null;
  private modelPath: string | null = null;
  private status: EngineStatus = 'unloaded';
  private operation: Promise<unknown> | null = null;
  private stopRequested = false;

  getStatus(): EngineStatus { return this.status; }
  getLoadedModelPath(): string | null { return this.modelPath; }

  async load(modelPath: string): Promise<void> {
    if (!modelPath.toLowerCase().endsWith('.gguf')) throw new Error('Choose a GGUF model file.');
    const normalizedPath = modelPath.startsWith('file://') ? modelPath : `file://${modelPath}`;
    if (this.context && this.modelPath === normalizedPath) return;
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
      });
      this.context = ctx;
      this.modelPath = normalizedPath;
      this.status = 'ready';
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
    this.stopRequested = false;
    this.status = 'generating';
    let accumulated = '';
    try {
      const result = await ctx.completion(
        {messages, n_predict: options.maxTokens, temperature: options.temperature, top_p: options.topP},
        (data: {token?: string; content?: string}) => {
          if (this.stopRequested) return;
          const delta = data.content ?? data.token ?? '';
          if (delta) { accumulated += delta; onToken(delta); }
        },
      );
      return (result?.text || accumulated).trim();
    } finally {
      this.status = this.context ? 'ready' : 'unloaded';
    }
  }

  async stop(): Promise<void> {
    this.stopRequested = true;
    if (this.context && this.status === 'generating') {
      await this.context.stopCompletion();
    }
  }

  async unload(): Promise<void> {
    const ctx = this.context;
    if (!ctx) { this.status = 'unloaded'; return; }
    if (this.status === 'generating') await this.stop();
    this.context = null;
    this.modelPath = null;
    this.status = 'unloaded';
    await ctx.release();
  }
}

export const localLlamaEngine = new LocalLlamaEngine();
