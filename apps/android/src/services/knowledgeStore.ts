import AsyncStorage from '@react-native-async-storage/async-storage';
import {keepLocalCopy, pick, types} from '@react-native-documents/picker';
import RNFS from 'react-native-fs';

const KEY = 'prim.android.knowledgeDocuments.v1';
const MAX_CHARS = 600000;
type KnowledgeDocument = {id: string; name: string; path: string; text: string; addedAt: number};

async function readAll(): Promise<KnowledgeDocument[]> {
  try {
    const raw = await AsyncStorage.getItem(KEY);
    const value: unknown = raw ? JSON.parse(raw) : [];
    return Array.isArray(value) ? value.filter((x): x is KnowledgeDocument =>
      !!x && typeof x.id === 'string' && typeof x.name === 'string' &&
      typeof x.path === 'string' && typeof x.text === 'string' &&
      typeof x.addedAt === 'number') : [];
  } catch { return []; }
}

export type KnowledgeDocumentInfo = {id: string; name: string; addedAt: number};

export async function listKnowledgeDocuments(): Promise<KnowledgeDocumentInfo[]> {
  return (await readAll()).map(({id, name, addedAt}) => ({id, name, addedAt}));
}

export async function deleteKnowledgeDocument(id: string): Promise<void> {
  const docs = await readAll();
  const target = docs.find(doc => doc.id === id);
  if (target) {
    const path = target.path.startsWith('file://') ? target.path.slice(7) : target.path;
    await RNFS.unlink(path).catch(() => {});
  }
  await AsyncStorage.setItem(KEY, JSON.stringify(docs.filter(doc => doc.id !== id)));
}

export async function importKnowledgeDocument(): Promise<string | null> {
  const [file] = await pick({type: [types.allFiles], allowMultiSelection: false});
  if (!file) return null;
  const name = file.name || 'document.txt';
  if (!/\.(txt|md|markdown|csv|json|log)$/i.test(name)) {
    throw new Error('Choose TXT, Markdown, CSV, JSON or LOG. PDF extraction is not included yet.');
  }
  const safeName = name.replace(/[\\/:*?"<>|]/g, '_');
  const [copy] = await keepLocalCopy({
    files: [{uri: file.uri, fileName: safeName}],
    destination: 'documentDirectory',
  });
  if (copy.status !== 'success') throw new Error(copy.copyError || 'Could not copy the document into PRIM storage.');
  const path = copy.localUri.startsWith('file://') ? copy.localUri.slice(7) : copy.localUri;
  const stat = await RNFS.stat(path);
  if (Number(stat.size) > MAX_CHARS * 4) {
    await RNFS.unlink(path).catch(() => {});
    throw new Error('Document exceeds the current 600 KB text-index limit.');
  }
  const text = (await RNFS.readFile(path, 'utf8')).slice(0, MAX_CHARS).replace(/\x00/g, '');
  if (!text.trim()) throw new Error('The selected document contains no readable text.');
  const docs = await readAll();
  const next = [{id: String(Date.now()), name, path: copy.localUri, text, addedAt: Date.now()}, ...docs.filter(d => d.path !== copy.localUri)];
  await AsyncStorage.setItem(KEY, JSON.stringify(next));
  return name;
}

export async function retrieveKnowledge(query: string, limit = 4): Promise<string> {
  const terms = [...new Set(query.toLowerCase().match(/[a-z0-9]{3,}/g) || [])].slice(0, 32);
  if (!terms.length) return '';
  const docs = await readAll();
  const matches: {name: string; score: number; excerpt: string}[] = [];
  for (const doc of docs) {
    const paragraphs = doc.text.split(/\n+/).map(x => x.trim()).filter(Boolean);
    for (const paragraph of paragraphs) {
      const lower = paragraph.toLowerCase();
      const score = terms.reduce((n, term) => n + (lower.includes(term) ? 1 : 0), 0);
      if (score) matches.push({name: doc.name, score, excerpt: paragraph.slice(0, 1400)});
    }
  }
  return matches.sort((a, b) => b.score - a.score).slice(0, limit)
    .map((m, i) => '[' + (i + 1) + '] ' + m.name + ': ' + m.excerpt).join('\n\n');
}
