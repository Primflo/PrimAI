import {launchCamera, launchImageLibrary, type Asset} from 'react-native-image-picker';
import RNFS from 'react-native-fs';

export type ImageAttachment = {uri: string; name: string};

const MAX_IMAGE_BYTES = 12 * 1024 * 1024;
const IMAGE_DIRECTORY = `${RNFS.DocumentDirectoryPath}/prim-image-attachments`;

function pathFromUri(uri: string): string {
  const path = uri.startsWith('file://') ? uri.slice(7) : uri;
  try { return decodeURIComponent(path); } catch { return path; }
}

function supportedExtension(name: string): string {
  const extension = name.match(/\.(jpe?g|png|webp|bmp|gif)$/i)?.[0];
  return extension ? extension.toLowerCase() : '.jpg';
}

async function persistAsset(asset: Asset): Promise<ImageAttachment> {
  if (!asset.uri) throw new Error('The selected image has no readable file URI.');
  const name = asset.fileName || 'prim-image.jpg';
  if (asset.type && !asset.type.toLowerCase().startsWith('image/')) {
    throw new Error('Choose a photo image file.');
  }
  if (typeof asset.fileSize === 'number' && asset.fileSize > MAX_IMAGE_BYTES) {
    throw new Error('Choose an image smaller than 12 MB.');
  }

  await RNFS.mkdir(IMAGE_DIRECTORY);
  const extension = supportedExtension(name);
  const finalPath = `${IMAGE_DIRECTORY}/image-${Date.now()}-${Math.random().toString(36).slice(2, 9)}${extension}`;
  try {
    await RNFS.copyFile(pathFromUri(asset.uri), finalPath);
    const stat = await RNFS.stat(finalPath);
    const size = Number(stat.size);
    if (!Number.isFinite(size) || size <= 0) throw new Error('The selected image is empty or unreadable.');
    if (size > MAX_IMAGE_BYTES) throw new Error('Choose an image smaller than 12 MB.');
    return {uri: `file://${finalPath}`, name};
  } catch (error) {
    if (await RNFS.exists(finalPath).catch(() => false)) await RNFS.unlink(finalPath).catch(() => {});
    throw error;
  }
}

export async function pickImageAttachment(): Promise<ImageAttachment | null> {
  const result = await launchImageLibrary({
    mediaType: 'photo',
    selectionLimit: 1,
    quality: 0.72,
    maxWidth: 1024,
    maxHeight: 1024,
    includeBase64: false,
  });
  if (result.didCancel) return null;
  if (result.errorCode) throw new Error(result.errorMessage || `Image picker failed: ${result.errorCode}`);
  const asset = result.assets?.[0];
  return asset ? persistAsset(asset) : null;
}

export async function captureImageAttachment(): Promise<ImageAttachment | null> {
  const result = await launchCamera({
    mediaType: 'photo',
    cameraType: 'back',
    saveToPhotos: false,
    quality: 0.72,
    maxWidth: 1024,
    maxHeight: 1024,
    includeBase64: false,
  });
  if (result.didCancel) return null;
  if (result.errorCode) throw new Error(result.errorMessage || `Camera failed: ${result.errorCode}`);
  const asset = result.assets?.[0];
  return asset ? persistAsset(asset) : null;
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
      if (path.startsWith(IMAGE_DIRECTORY + '/')) referenced.add(path);
    }
  }
  for (const uri of extraUris) {
    if (!uri) continue;
    const path = pathFromUri(uri);
    if (path.startsWith(IMAGE_DIRECTORY + '/')) referenced.add(path);
  }
  const entries = await RNFS.readDir(IMAGE_DIRECTORY);
  await Promise.all(entries.filter(entry => entry.isFile() && !referenced.has(entry.path))
    .map(entry => RNFS.unlink(entry.path).catch(() => {})));
}

export async function deleteImageAttachment(uri: string): Promise<void> {
  const path = pathFromUri(uri);
  if (!path.startsWith(IMAGE_DIRECTORY + '/')) return;
  if (await RNFS.exists(path)) await RNFS.unlink(path);
}
