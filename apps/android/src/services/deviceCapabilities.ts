import DeviceInfo from 'react-native-device-info';

export type DeviceCapabilities = {
  deviceId: string;
  androidVersion: string;
  supportedAbis: string[];
  totalMemoryBytes: number;
  freeStorageBytes: number;
  recommendedContext: 1024 | 2048 | 4096;
  recommendedThreads: number;
  memoryClass: 'low' | 'standard' | 'high';
};

export async function getDeviceCapabilities(): Promise<DeviceCapabilities> {
  const [deviceId, androidVersion, abis, totalMemoryBytes, freeStorageBytes, cores] =
    await Promise.all([
      DeviceInfo.getDeviceId(),
      DeviceInfo.getSystemVersion(),
      DeviceInfo.supportedAbis(),
      DeviceInfo.getTotalMemory(),
      DeviceInfo.getFreeDiskStorage(),
      DeviceInfo.getNumberOfProcessors(),
    ]);

  const memoryGiB = totalMemoryBytes / (1024 ** 3);
  const memoryClass = memoryGiB < 4 ? 'low' : memoryGiB < 8 ? 'standard' : 'high';
  const recommendedContext = memoryGiB < 4 ? 1024 : memoryGiB < 8 ? 2048 : 4096;
  return {
    deviceId,
    androidVersion,
    supportedAbis: abis,
    totalMemoryBytes,
    freeStorageBytes,
    recommendedContext,
    recommendedThreads: Math.max(2, Math.min(6, cores || 4)),
    memoryClass,
  };
}

export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return 'Unknown';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return `${value.toFixed(unit === 0 ? 0 : 1)} ${units[unit]}`;
}
