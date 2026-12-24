# OGAM integration plan for PRIM

## Decision

Use [off-grid-ai/OGAM](https://github.com/off-grid-ai/OGAM) as the reference implementation and feature foundation for PRIM's React Native Android runtime. Keep PRIM's own interface and original Ubuntu HEART renderer. Do not ship OGAM's screens, branding, navigation theme, or product identity.

This is a selective port, not a blind copy of the complete OGAM repository. OGAM's current app is coupled to sibling `../shared/packages/*` packages, its own Metro resolver, app bootstrap, native Kotlin modules, Gradle configuration, and platform-specific configuration. Copying only its `src/` tree into this standalone app would leave unresolved packages and native integrations.

## Upstream features to port

1. **Inference foundation:** `llama.rn` (OGAM's `@ogai/llama.rn` 0.13.0 fork), GGUF loading, token streaming, cancellation, context settings, and safe model unload.
2. **Device capability:** device/ABI/RAM detection and conservative CPU-first defaults. Enable accelerators only after runtime capability checks; never promise GPU/NPU support on every Android phone.
3. **Model lifecycle:** user-selected model files, download queue, progress, pause/resume/retry, checksums, storage validation, and model metadata. Keep model binaries out of Git.
4. **Conversation:** persistent local history, message streaming, markdown rendering, generation settings, and model/session state.
5. **Attachments and vision:** image/document pickers and PDF/text extraction; VLM only when the selected model and its matching projector are both supported.
6. **Speech:** on-device Whisper transcription with explicit microphone permission and user-controlled recording.
7. **Quality:** unit tests, Android build checks, device smoke tests, and performance/memory profiling.

## PRIM interface boundary

- Keep `App.tsx` and `src/theme.ts` as the PRIM presentation layer.
- Keep the original Ubuntu HEART HTML/JS assets under `android/app/src/main/assets/prim-heart/`; render them through the WebView component.
- Add typed service modules and Zustand stores behind the existing interface. UI components must not call native inference APIs directly.
- Replace the current interface-only message notice only after the native inference adapter has passed an Android smoke test.
- Keep model manager, history, attachment, and settings screens in PRIM's visual language.

## Initial dependency set

The package manifest starts with the upstream inference binding and the small set of supporting libraries for state, device information, local persistence, markdown, image/document selection, and speech. Native modules still require a generated Android Gradle wrapper and real-device verification before they can be considered integrated.

## Important upstream constraints

- OGAM's root package references many `file:../shared/packages/*` packages. Those sibling packages are not part of this PRIM repository; its app cannot be copied as a standalone package without porting/replacing those dependencies.
- OGAM has custom Android Kotlin modules and Gradle changes for downloads, model assets, and hardware-specific features. These must be reviewed and ported individually rather than copied wholesale.
- Preserve the upstream MIT copyright and licence notice when reusing OGAM code. Model files and third-party dependencies retain their own licences.
- Do not copy OGAM's bundled model binaries, build outputs, debug keystore, signing material, or user data.
- Avoid adding broad storage, calendar, network-server, or background-service permissions until a PRIM feature specifically requires them. Keep local services bound to loopback by default.

## Implementation status

- [x] PRIM React Native interface foundation.
- [x] Original Ubuntu HEART assets added to the Android asset path.
- [x] Initial OGAM-compatible dependency set declared.
- [ ] Generate and verify the native Android wrapper without overwriting HEART assets.
- [ ] Implement a typed llama.cpp adapter and streaming chat.
- [ ] Implement model import/download and persistent history.
- [ ] Add image/document and VLM support.
- [ ] Add optional Whisper transcription.
- [ ] Run Android CI and test on physical ARM64 devices.
