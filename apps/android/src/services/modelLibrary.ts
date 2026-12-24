import AsyncStorage from '@react-native-async-storage/async-storage';
import {pick, types} from '@react-native-documents/picker';
import RNFS from 'react-native-fs';

const MODEL_DIR = `${RNFS.DocumentDirectoryPath}/prim-models`;
const ACTIVE_MODEL_KEY = 'prim.android.activeModelPath';

export async function getSavedModelPath(): Promise<string | null> {
  return AsyncStorage.getItem(ACTIVE_MODEL_KEY);
}

export async function importGgufModel(): Promise<{path: string; name: string} | null> {
  const [file] = await pick({type: [types.allFiles], allowMultiSelection: false});
  if (!file) return null;
  const name = file.name || 'imported-model.gguf';
  if (!name.toLowerCase().endsWith('.gguf')) {
    throw new Error('PRIM currently imports GGUF text models. Vision projectors are added in the vision phase.');
  }
  await RNFS.mkdir(MODEL_DIR);
  const safeName = name.replace(/[\\/:*?"<>|]/g, '_');
  const destination = `${MODEL_DIR}/${Date.now()}-${safeName}`;
  await RNFS.copyFile(file.uri, destination);
  await AsyncStorage.setItem(ACTIVE_MODEL_KEY, destination);
  return {path: destination, name};
}
