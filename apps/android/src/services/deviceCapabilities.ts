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
  const [deviceId, androidVersion, abis, totalMemoryBytes, freeStorageBytes] =
    await Promise.all([
      DeviceInfo.getDeviceId(),
      DeviceInfo.getSystemVersion(),
      DeviceInfo.supportedAbis(),
      DeviceInfo.getTotalMemory(),
      DeviceInfo.getFreeDiskStorage(),
    ]);

  const memoryGiB = totalMemoryBytes / (1024 ** 3);
  const memoryClass = memoryGiB < 4 ? 'low' : memoryGiB < 8 ? 'standard' : 'high';
  const recommendedContext = memoryGiB < 4 ? 1024 : memoryGiB < 8 ? 2048 : 4096;

  // react-native-device-info does not expose a portable processor-count API
  // on every supported Android build. Keep a conservative CPU default.
  return {
    deviceId,
    androidVersion,
    supportedAbis: abis,
    totalMemoryBytes,
    freeStorageBytes,
    recommendedContext,
    recommendedThreads: 4,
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
