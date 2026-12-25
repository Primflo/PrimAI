import AsyncStorage from '@react-native-async-storage/async-storage';
import {keepLocalCopy, pick, types} from '@react-native-documents/picker';
import RNFS from 'react-native-fs';

const ACTIVE_MODEL_KEY = 'prim.android.activeModelPath';
const MODEL_LIBRARY_KEY = 'prim.android.modelLibrary.v1';

export type LocalModel = {
  id: string;
  name: string;
  path: string;
  sizeBytes: number;
  addedAt: number;
};

function filePath(uri: string): string {
  return uri.startsWith('file://') ? uri.slice('file://'.length) : uri;
}

function fileUri(path: string): string {
  return path.startsWith('file://') ? path : `file://${path}`;
}

async function readLibrary(): Promise<LocalModel[]> {
  const raw = await AsyncStorage.getItem(MODEL_LIBRARY_KEY);
  if (!raw) return [];
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((item): item is LocalModel =>
      !!item &&
      typeof item === 'object' &&
      typeof (item as LocalModel).id === 'string' &&
      typeof (item as LocalModel).name === 'string' &&
      typeof (item as LocalModel).path === 'string' &&
      typeof (item as LocalModel).sizeBytes === 'number' &&
      typeof (item as LocalModel).addedAt === 'number',
    );
  } catch {
    return [];
  }
}

async function writeLibrary(models: LocalModel[]): Promise<void> {
  await AsyncStorage.setItem(MODEL_LIBRARY_KEY, JSON.stringify(models));
}

export async function listGgufModels(): Promise<LocalModel[]> {
  const models = await readLibrary();
  const valid: LocalModel[] = [];
  for (const model of models) {
    try {
      if (await RNFS.exists(filePath(model.path))) valid.push(model);
    } catch {
      // Ignore stale paths; the next write prunes them.
    }
  }
  if (valid.length !== models.length) await writeLibrary(valid);
  return valid.sort((a, b) => b.addedAt - a.addedAt);
}

export async function getSavedModelPath(): Promise<string | null> {
  const path = await AsyncStorage.getItem(ACTIVE_MODEL_KEY);
  if (!path) return null;
  if (await RNFS.exists(filePath(path))) return fileUri(path);
  await AsyncStorage.removeItem(ACTIVE_MODEL_KEY);
  return null;
}

export async function setActiveModelPath(path: string): Promise<void> {
  await AsyncStorage.setItem(ACTIVE_MODEL_KEY, fileUri(path));
}

export async function importGgufModel(): Promise<{path: string; name: string; sizeBytes: number} | null> {
  const [file] = await pick({type: [types.allFiles], allowMultiSelection: false});
  if (!file) return null;
  const name = file.name || 'imported-model.gguf';
  if (!name.toLowerCase().endsWith('.gguf')) {
    throw new Error('Choose a .gguf model file. Vision projectors are managed separately.');
  }

  const safeName = name.replace(/[\\/:*?"<>|]/g, '_');
  const [copy] = await keepLocalCopy({
    files: [{uri: file.uri, fileName: safeName}],
    destination: 'documentDirectory',
  });
  if (copy.status !== 'success') throw new Error(copy.copyError || 'Could not copy the model into PRIM storage.');

  const path = fileUri(copy.localUri);
  const stat = await RNFS.stat(filePath(path));
  const sizeBytes = Number(stat.size);
  if (!Number.isFinite(sizeBytes) || sizeBytes < 1024) {
    await RNFS.unlink(filePath(path)).catch(() => {});
    throw new Error('The selected file is too small to be a valid GGUF model.');
  }

  const model: LocalModel = {
    id: `${Date.now()}-${safeName}`,
    name,
    path,
    sizeBytes,
    addedAt: Date.now(),
  };
  const models = await readLibrary();
  await writeLibrary([model, ...models.filter(item => item.path !== path)]);
  await setActiveModelPath(path);
  return {path, name, sizeBytes};
}

export async function deleteGgufModel(path: string): Promise<void> {
  const normalized = filePath(path);
  if (await RNFS.exists(normalized)) await RNFS.unlink(normalized);
  const models = await readLibrary();
  await writeLibrary(models.filter(model => model.path !== path));
  if ((await AsyncStorage.getItem(ACTIVE_MODEL_KEY)) === path) {
    await AsyncStorage.removeItem(ACTIVE_MODEL_KEY);
  }
}
