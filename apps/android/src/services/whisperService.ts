import AsyncStorage from '@react-native-async-storage/async-storage';
import {keepLocalCopy, pick} from '@react-native-documents/picker';
import {initWhisper} from 'whisper.rn';

let whisperContext: Awaited<ReturnType<typeof initWhisper>> | null = null;
let loadedModelPath: string | null = null;
let activeStop: (() => Promise<void>) | null = null;
const WHISPER_MODEL_KEY = 'prim.android.whisperModelPath';

export async function getSavedWhisperModelPath(): Promise<string | null> {
  return AsyncStorage.getItem(WHISPER_MODEL_KEY);
}

function asFileUri(path: string): string {
  return path.startsWith('file://') ? path : `file://${path}`;
}

export async function importWhisperModel(): Promise<{path: string; name: string} | null> {
  const [file] = await pick({type: ['application/octet-stream'], allowMultiSelection: false});
  if (!file) return null;
  const name = file.name || 'whisper-model.bin';
  if (!/\.(bin|gguf)$/i.test(name)) {
    throw new Error('Choose a supported Whisper model file (.bin or .gguf).');
  }
  const [copy] = await keepLocalCopy({
    files: [{uri: file.uri, fileName: name.replace(/[\\/:*?"<>|]/g, '_')}],
    destination: 'documentDirectory',
  });
  if (copy.status !== 'success') throw new Error(copy.copyError || 'Could not copy the Whisper model.');
  const path = asFileUri(copy.localUri);
  await AsyncStorage.setItem(WHISPER_MODEL_KEY, path);
  return {path, name};
}

export async function importAudioForTranscription(): Promise<{path: string; name: string} | null> {
  const [file] = await pick({type: ['audio/*'], allowMultiSelection: false});
  if (!file) return null;
  const name = file.name || 'audio-file';
  const [copy] = await keepLocalCopy({
    files: [{uri: file.uri, fileName: name.replace(/[\\/:*?"<>|]/g, '_')}],
    destination: 'cachesDirectory',
  });
  if (copy.status !== 'success') throw new Error(copy.copyError || 'Could not access the selected audio file.');
  return {path: asFileUri(copy.localUri), name};
}

export async function transcribeAudioFile(
  modelPath: string,
  audioPath: string,
  onProgress?: (text: string) => void,
): Promise<string> {
  if (!whisperContext || loadedModelPath !== modelPath) {
    if (whisperContext) {
      await whisperContext.release();
      whisperContext = null;
      loadedModelPath = null;
    }
    whisperContext = await initWhisper({filePath: asFileUri(modelPath), useGpu: false});
    loadedModelPath = modelPath;
  }

  const {stop, promise} = whisperContext.transcribe(asFileUri(audioPath), {language: 'auto'});
  activeStop = stop;
  try {
    const result = await promise;
    const text = (result.result || '').trim();
    if (text) onProgress?.(text);
    return text;
  } finally {
    activeStop = null;
  }
}

export async function stopTranscription(): Promise<void> {
  if (activeStop) await activeStop();
}

export async function releaseWhisper(): Promise<void> {
  await stopTranscription();
  if (whisperContext) await whisperContext.release();
  whisperContext = null;
  loadedModelPath = null;
}
