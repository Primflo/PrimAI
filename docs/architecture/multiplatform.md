# PRIM multiplatform architecture

## Repository boundary

This repository is the canonical home for PRIM platform applications and shared product documentation. Platform implementations stay isolated under `apps/`. Shared behavior is specified in `docs/` first; platform code can implement it independently.

## Android decision

Use bare React Native with TypeScript rather than Flutter for the Android application. This aligns with OGAM's React Native / llama.cpp implementation patterns and makes it easier to study its native inference, streaming, and multimodal integration.

OGAM is a reference, not a drop-in dependency. Its local sibling packages and native build setup must be audited before any code is reused. Preserve applicable MIT copyright and licence notices when reusing code. Model weights have their own licences.

## Linux preservation

The current Linux desktop app at the user's local project location is not modified by this Android migration. Its UI, HEART orb, colors, chat behavior, and interaction patterns are the product reference. Do not move, rename, or rewrite the local desktop project as part of Android work.

A repository copy of Linux PRIM may be added later under `apps/linux`, but only after a separate archive/backup and a source review. The desktop runtime and model files are never copied into Android source control.

## Model lifecycle

- Never commit GGUF, mmproj, Whisper, or other large model binaries.
- Store only model catalogue metadata, expected file names, sizes, checksums, and licence/source URLs.
- Support user-selected local files first; add verified downloads as a separate feature.
- Keep model storage outside the application source tree and explain device storage requirements.
- Test with a small, legally redistributable fixture or mocked inference adapter in CI; do not download multi-gigabyte weights in Actions.

## Android implementation phases

1. React Native shell and PRIM interface recreation.
2. Navigation, composer, attachment affordance, and HEART orb animation.
3. Android native llama.cpp binding and streaming chat.
4. Local model import/management and persistent conversation history.
5. Vision support with compatible VLM + projector handling.
6. Device testing, performance profiling, release signing, and APK distribution.

## Quality and safety gates

- Keep work on feature branches; do not push experimental changes to `main`.
- Keep the Flutter prototype on its backup branch until the React Native replacement is validated.
- Run TypeScript lint/type checks and Android build checks before merging.
- Do not expose a local inference server to the LAN without authentication and an explicit user-controlled setting.
- Do not claim a feature works until it is implemented and tested on a real Android device.
