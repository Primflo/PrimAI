# PRIM Android

React Native + TypeScript interface foundation for PRIM.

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
