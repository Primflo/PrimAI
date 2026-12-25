import AsyncStorage from '@react-native-async-storage/async-storage';
import {keepLocalCopy, pick, types} from '@react-native-documents/picker';
import RNFS from 'react-native-fs';

const KEY = 'prim.android.visionProjectorPath.v1';
const pathOf = (uri: string) => uri.startsWith('file://') ? uri.slice(7) : uri;
const uriOf = (path: string) => path.startsWith('file://') ? path : 'file://' + path;

export async function getVisionProjectorPath(): Promise<string | null> {
  const path = await AsyncStorage.getItem(KEY);
  if (!path) return null;
  if (await RNFS.exists(pathOf(path))) return uriOf(path);
  await AsyncStorage.removeItem(KEY);
  return null;
}

export async function importVisionProjector(): Promise<{path: string; name: string} | null> {
  const [file] = await pick({type: [types.allFiles], allowMultiSelection: false});
  if (!file) return null;
  const name = file.name || 'mmproj-model.gguf';
  if (!/mmproj.*\.gguf$/i.test(name)) {
    throw new Error('Choose the matching mmproj GGUF projector file for your vision model.');
  }
  const safeName = name.replace(/[\\/:*?"<>|]/g, '_');
  const [copy] = await keepLocalCopy({files: [{uri: file.uri, fileName: safeName}], destination: 'documentDirectory'});
  if (copy.status !== 'success') throw new Error(copy.copyError || 'Could not copy the projector.');
  const path = uriOf(copy.localUri);
  const localPath = pathOf(path);
  if (!(await RNFS.exists(localPath))) {
    throw new Error('The copied projector file could not be found in PRIM storage.');
  }
  const stat = await RNFS.stat(localPath);
  if (Number(stat.size) < 1024) {
    await RNFS.unlink(localPath).catch(() => {});
    throw new Error('The selected projector file is too small.');
  }
  await AsyncStorage.setItem(KEY, path);
  return {path, name};
}
