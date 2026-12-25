import AsyncStorage from '@react-native-async-storage/async-storage';

const STORAGE_KEY = 'prim.android.generationSettings.v1';

export type GenerationSettings = {
  temperature: number;
  topP: number;
  maxTokens: number;
};

export const DEFAULT_GENERATION_SETTINGS: GenerationSettings = {
  temperature: 0.7,
  topP: 0.8,
  maxTokens: 512,
};

function clampSettings(value: Partial<GenerationSettings>): GenerationSettings {
  return {
    temperature: Math.min(1.5, Math.max(0, Number(value.temperature ?? DEFAULT_GENERATION_SETTINGS.temperature))),
    topP: Math.min(1, Math.max(0.1, Number(value.topP ?? DEFAULT_GENERATION_SETTINGS.topP))),
    maxTokens: Math.min(2048, Math.max(64, Math.round(Number(value.maxTokens ?? DEFAULT_GENERATION_SETTINGS.maxTokens) / 64) * 64)),
  };
}

export async function loadGenerationSettings(): Promise<GenerationSettings> {
  const raw = await AsyncStorage.getItem(STORAGE_KEY);
  if (!raw) return DEFAULT_GENERATION_SETTINGS;
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== 'object') return DEFAULT_GENERATION_SETTINGS;
    return clampSettings(parsed as Partial<GenerationSettings>);
  } catch {
    return DEFAULT_GENERATION_SETTINGS;
  }
}

export async function saveGenerationSettings(settings: GenerationSettings): Promise<void> {
  await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(clampSettings(settings)));
}
