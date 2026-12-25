import {keepLocalCopy, pick, types} from '@react-native-documents/picker';

export type ImageAttachment = {uri: string; name: string};

const MAX_IMAGE_BYTES = 12 * 1024 * 1024;
const IMAGE_EXTENSIONS = /\\.(jpe?g|png|webp|bmp|gif)$/i;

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
  const safeName = name.replace(/[\\\\/:*?"<>|]/g, '_');
  const [copy] = await keepLocalCopy({
    files: [{uri: file.uri, fileName: safeName}],
    destination: 'documentDirectory',
  });
  if (copy.status !== 'success') throw new Error(copy.copyError || 'Could not copy the selected image into PRIM storage.');
  return {uri: copy.localUri, name};
}
