# PRIM Android

React Native + TypeScript Android application. PRIM keeps its own interface and embeds the original Ubuntu HEART renderer from `android/app/src/main/assets/prim-heart/`. The app brand subtitle is **PRITAM**.

## Implemented in this branch

- Dark graphite PRIM interface with the original animated HEART WebGL renderer.
- Local GGUF model import, selection, deletion, load/unload, and CPU-first inference through `llama.rn`.
- Streaming local text generation and stop control.
- Persistent local conversation history.
- Device capability summary and conservative context/thread recommendations.
- Offline audio-file transcription through imported Whisper models.
- Markdown rendering for assistant responses.
- Persistent generation controls for temperature, top-p and maximum response tokens.
- Vision projector import and local pairing with a selected GGUF model through llama.rn multimodal initialization (image attachment/chat UI is still pending).
- App-private storage for imported models, conversations and generation preferences.

## Still required before feature-complete

This branch is an active port, not yet full OGAM parity. The following require implementation and verification: image attachment and image-question chat (projector import and initialization foundation is present); PDF extraction and advanced local retrieval; live microphone recording and dictation; robust model catalog/download management; tool calling; project/persona management; optional remote OpenAI-compatible providers with secure credential storage; image generation; network/MCP integrations; accessibility and responsive layout validation; and automated/runtime tests across physical Android devices.

Do not represent unsupported controls as working features. PDF extraction needs a native Android implementation before PDFs can be indexed. Do not commit GGUF, mmproj, Whisper, embedding or image-generation model binaries.

## Development

Requires Node.js 20.19.4+, Android SDK/NDK versions configured in Gradle, and Android Studio.

```sh
npm install
npm run typecheck
cd android && ./gradlew assembleDebug
```
