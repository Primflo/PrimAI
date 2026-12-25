declare module 'whisper.rn' {
  export type WhisperTranscribeResult = {
    result: string;
    isAborted?: boolean;
    segments?: Array<{
      text?: string;
      t0?: number;
      t1?: number;
    }>;
  };

  export type WhisperTranscription = {
    stop: () => Promise<void>;
    promise: Promise<WhisperTranscribeResult>;
  };

  export type WhisperContext = {
    transcribe: (
      audioPath: string,
      options?: {language?: string; [key: string]: unknown},
    ) => WhisperTranscription;
    release: () => Promise<void>;
  };

  export function initWhisper(options: {
    filePath: string;
    useGpu?: boolean;
    nThreads?: number;
    [key: string]: unknown;
  }): Promise<WhisperContext>;
}
