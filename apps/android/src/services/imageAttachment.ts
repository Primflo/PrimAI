import {keepLocalCopy, pick, types} from '@react-native-documents/picker';
import RNFS from 'react-native-fs';

export type ImageAttachment = {uri: string; name: string};

const MAX_IMAGE_BYTES = 12 * 1024 * 1024;
const IMAGE_EXTENSIONS = /\.(jpe?g|png|webp|bmp|gif)$/i;
const IMAGE_DIRECTORY = `${RNFS.DocumentDirectoryPath}/prim-image-attachments`;

function pathFromUri(uri: string): string {
  const path = uri.startsWith('file://') ? uri.slice(7) : uri;
  try { return decodeURIComponent(path); } catch { return path; }
}

function isManagedImagePath(path: string): boolean {
  return path.startsWith(IMAGE_DIRECTORY + '/');
}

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

  const temporaryPath = pathFromUri(copy.localUri);
  let finalPath: string | null = null;
  try {
    if (!(await RNFS.exists(temporaryPath))) throw new Error('The copied image could not be found in PRIM storage.');
    const stat = await RNFS.stat(temporaryPath);
    const size = Number(stat.size);
    if (!Number.isFinite(size) || size <= 0) throw new Error('The selected image is empty or unreadable.');
    if (size > MAX_IMAGE_BYTES) throw new Error('Choose an image smaller than 12 MB for reliable on-device processing.');

    await RNFS.mkdir(IMAGE_DIRECTORY);
    const extension = (safeName.match(/\.[a-z0-9]+$/i)?.[0] || '.img').toLowerCase();
    finalPath = `${IMAGE_DIRECTORY}/image-${Date.now()}-${Math.random().toString(36).slice(2, 9)}${extension}`;
    await RNFS.moveFile(temporaryPath, finalPath);
    return {uri: `file://${finalPath}`, name};
  } catch (error) {
    if (await RNFS.exists(temporaryPath).catch(() => false)) await RNFS.unlink(temporaryPath).catch(() => {});
    if (finalPath && await RNFS.exists(finalPath).catch(() => false)) await RNFS.unlink(finalPath).catch(() => {});
    throw error;
  }
}

export async function cleanupUnreferencedImageAttachments(
  conversations: Array<{messages: Array<{imageUri?: string}>}>,
  extraUris: Array<string | undefined> = [],
): Promise<void> {
  if (!(await RNFS.exists(IMAGE_DIRECTORY))) return;
  const referenced = new Set<string>();
  for (const conversation of conversations) {
    for (const message of conversation.messages) {
      if (!message.imageUri) continue;
      const path = pathFromUri(message.imageUri);
      if (isManagedImagePath(path)) referenced.add(path);
    }
  }
  for (const uri of extraUris) {
    if (!uri) continue;
    const path = pathFromUri(uri);
    if (isManagedImagePath(path)) referenced.add(path);
  }

  const entries = await RNFS.readDir(IMAGE_DIRECTORY);
  await Promise.all(entries.filter(entry => entry.isFile() && !referenced.has(entry.path))
    .map(entry => RNFS.unlink(entry.path).catch(() => {})));
}

export async function deleteImageAttachment(uri: string): Promise<void> {
  const path = pathFromUri(uri);
  if (!isManagedImagePath(path)) return;
  if (await RNFS.exists(path)) await RNFS.unlink(path);
}
