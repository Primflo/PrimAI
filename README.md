# PRIM

PRIM is a local-first personal AI assistant. This repository is the **single multiplatform home** for PRIM's platform applications and shared engineering documentation.

## Android APK

**[Download the latest PRIM Android APK](https://github.com/Primflo/PrimAI/releases/tag/android-latest)**

The Android CI workflow builds the debug APK and publishes it to this rolling prerelease after a successful build. The same release link is kept stable for future builds. You must be signed in and have access to this private repository to download it.

[View Android build status and logs](https://github.com/Primflo/PrimAI/actions/workflows/android-rn-apk.yml)

## Platform strategy

- **Android:** React Native + TypeScript, with a native on-device inference layer based on llama.cpp / `llama.rn`.
- **Linux:** the existing Python / PySide6 desktop application remains a separate, untouched working installation. Its design and behavior are the reference for the Android experience. A repository-managed Linux app can be added under `apps/linux` after its source is safely backed up and reviewed.
- **Future platforms:** additional apps can live under `apps/<platform>` without mixing platform-specific code.

## Product principles

- Preserve PRIM's own interface and identity: dark graphite surfaces, neon-red accents, and the HEART orb.
- Local-first inference with user-controlled GGUF model import and storage.
- Keep model weights out of Git. Store model metadata, download configuration, and checksums instead.
- Keep platform code isolated while sharing product specifications, design tokens, and documentation.

## Repository layout

```text
apps/
  android/       React Native Android application
  linux/         reserved for a reviewed desktop source copy
  windows/       reserved for a future Windows app
docs/
  architecture/  platform and runtime decisions
  design/        PRIM interface specifications
```

The existing Flutter interface prototype is preserved on the `backup/flutter-android-interface` branch while the Android implementation moves to React Native.

## Development status

The Android React Native foundation is being prepared. Local inference, model management, persistent chat history, and vision support will be added in separate tested phases.

## Model files

Do not commit GGUF weights, projector files, or other large model binaries. During development, select a local model file on the device or use a documented model download source. Model licences must be checked independently of the app's code licence.
