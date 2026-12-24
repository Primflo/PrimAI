# PRIM Android

React Native + TypeScript Android application. PRIM keeps its own interface and embeds the original Ubuntu HEART renderer from `android/app/src/main/assets/prim-heart/`.

## Current implementation

- PRIM dark interface and original HEART WebGL renderer.
- Initial local text-inference adapter using `llama.rn`.
- GGUF model import into app-private storage.
- CPU-first model loading with a conservative 2K context baseline.
- No model weights are stored in Git.

## Current limitations

This is the first engine integration step, not OGAM feature parity. GPU offload, robust memory/device profiling, split GGUF models, model downloads/catalogue, projector linking, multimodal chat, streaming UI recovery, persistent conversations and other OGAM capabilities remain future work. Test on physical ARM64 devices before treating inference as production-ready.

## Development

Requires Node.js 20.19.4+, Android SDK/NDK versions configured in the Gradle project, and Android Studio.

```sh
npm install
npm run typecheck
cd android && ./gradlew assembleDebug
```

Never commit GGUF, mmproj, Whisper, embedding or image-generation model binaries.
