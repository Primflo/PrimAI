# PRIM Android

A separate Android-first version of PRIM, built with Flutter and designed around a local-first AI experience.

## Current status

This repository starts with the **interface foundation**. The chat screen, visual identity, responsive layout, and interactive message composer are being built before connecting the on-device inference engine.

## Design direction

- Dark graphite interface with restrained neon-red accents
- PRIM identity and animated HEART visual
- Conversation-first layout with a compact model/status header
- Message composer and attachment affordance
- Dedicated entry points for chat history and model settings

## Planned architecture

- Flutter UI and Android application shell
- Local GGUF model management
- llama.cpp-based on-device inference
- Local conversation storage
- Vision support after a compatible vision model/runtime is selected

## Build

The Android GitHub Actions workflow will generate the Android platform project, analyze the Flutter source, and build a debug APK.

The existing Linux desktop PRIM project is separate and is not modified by this repository.
