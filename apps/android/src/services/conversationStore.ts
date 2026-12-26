import AsyncStorage from '@react-native-async-storage/async-storage';

export type StoredMessage = {
  id: string;
  text: string;
  role: 'user' | 'assistant';
  imageUri?: string;
};

export type StoredConversation = {
  id: string;
  title: string;
  updatedAt: number;
  messages: StoredMessage[];
};

const STORAGE_KEY = 'prim.android.conversations.v1';

export async function loadConversations(): Promise<StoredConversation[]> {
  const raw = await AsyncStorage.getItem(STORAGE_KEY);
  if (!raw) return [];
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((item): item is StoredConversation =>
      !!item && typeof item === 'object' &&
      typeof (item as StoredConversation).id === 'string' &&
      typeof (item as StoredConversation).title === 'string' &&
      typeof (item as StoredConversation).updatedAt === 'number' &&
      Array.isArray((item as StoredConversation).messages),
    ).sort((a, b) => b.updatedAt - a.updatedAt);
  } catch {
    return [];
  }
}

// Serialize read/modify/write operations so concurrent token updates cannot
// overwrite a newer conversation snapshot with an older one.
let writeQueue: Promise<void> = Promise.resolve();

function enqueueWrite(operation: () => Promise<void>): Promise<void> {
  const next = writeQueue.catch(() => {}).then(operation);
  writeQueue = next;
  return next;
}

export function saveConversation(conversation: StoredConversation): Promise<void> {
  return enqueueWrite(async () => {
    const current = await loadConversations();
    const next = [conversation, ...current.filter(item => item.id !== conversation.id)]
      .sort((a, b) => b.updatedAt - a.updatedAt);
    await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  });
}

export function deleteConversation(id: string): Promise<void> {
  return enqueueWrite(async () => {
    const current = await loadConversations();
    await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(current.filter(item => item.id !== id)));
  });
}
