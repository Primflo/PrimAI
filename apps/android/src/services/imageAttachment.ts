import {keepLocalCopy, pick, types} from '@react-native-documents/picker';
import RNFS from 'react-native-fs';

export type ImageAttachment = {uri: string; name: string};

const MAX_IMAGE_BYTES = 12 * 1024 * 1024;
const IMAGE_EXTENSIONS = /\.(jpe?g|png|webp|bmp|gif)$/i;

export async function pickImageAttachment(): Promise<ImageAttachment | null> {
  const [file] = await pick({type: [types.images], allowMultiSelection: false});
  if (!file) return null;
  const name = file.name || 'prim-image.jpg';
  const mime = (file.type || '').toLowerCase();
  if (!(mime.startsWith('image/') || IMAGE_EXTENSIONS.test(name))) {
    throw new Error('Choose a supported image file (JPG, PNG, WEBP, BMP or GIF).');
  }
  if (typeof file.size === 'number' && file.size > MAX_IMAGE_BYTES) {
    throw new Error('Choose an image smaller than 12 MB for reliable on-device processing.');
  }
  const safeName = name.replace(/[\\/:*?"<>|]/g, '_');
  const [copy] = await keepLocalCopy({
    files: [{uri: file.uri, fileName: safeName}],
    destination: 'documentDirectory',
  });
  if (copy.status !== 'success') throw new Error(copy.copyError || 'Could not copy the selected image into PRIM storage.');
  const uri = copy.localUri.startsWith('file://') ? copy.localUri : `file://${copy.localUri}`;
  const localPath = uri.startsWith('file://') ? uri.slice(7) : uri;
  if (!(await RNFS.exists(localPath))) {
    throw new Error('The copied image could not be found in PRIM storage.');
  }
  const stat = await RNFS.stat(localPath);
  const size = Number(stat.size);
  if (!Number.isFinite(size) || size <= 0) {
    await RNFS.unlink(localPath).catch(() => {});
    throw new Error('The selected image is empty or unreadable.');
  }
  if (size > MAX_IMAGE_BYTES) {
    await RNFS.unlink(localPath).catch(() => {});
    throw new Error('Choose an image smaller than 12 MB for reliable on-device processing.');
  }
  return {uri, name};
}
