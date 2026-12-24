# PRIM Android

React Native + TypeScript interface foundation for PRIM.

## Original Ubuntu HEART orb

The Android chat screen now embeds the original Linux HEART renderer rather than a React Native approximation. The original `prim.html` and `dist/main.js` are kept under `android/app/src/main/assets/prim-heart/` and displayed through `react-native-webview`. Its WebGL2 renderer may still depend on the Android System WebView and GPU supporting the required WebGL2 float-render-target extension; this must be checked on real devices. The native Android project wrapper is still pending, so the asset path is prepared but the app is not yet an installable APK.

## Current scope

- PRIM dark graphite and neon-red design tokens.
- Chat interface shell with a pulsing HEART orb.
- Local message composer and attachment affordance.
- Chat, History, and Settings navigation surfaces.
- Explicit placeholder state until the on-device inference engine is integrated.

## Development

This directory contains the React Native application source and package configuration. The native Android project wrapper and llama.cpp runtime integration are separate implementation steps.

Requirements:
- Node.js 20.19.4 or newer.
- Android Studio and Android SDK for device builds.

Install dependencies:

```sh
npm install
```

Type-check:

```sh
npm run typecheck
```

The chat composer currently provides interface behavior only. It does not generate AI responses until the local inference layer is connected.

Do not add GGUF or mmproj model files to this repository.
