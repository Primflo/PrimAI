# OGAM feature migration into PRIM

## Scope and rules

PRIM will implement the useful OGAM capabilities behind PRIM's own React Native interface and original Ubuntu HEART renderer. OGAM is an architectural and source reference, not a replacement UI. This is a selective migration: upstream source that depends on OGAM-only packages, services, build scripts, product tiers, or platform-specific assumptions must be adapted and tested rather than copied with broken imports.

- Upstream: https://github.com/off-grid-ai/OGAM
- Upstream license: MIT; see [OGAM-LICENSE](../../third_party/OGAM-LICENSE).
- Preserve upstream copyright and license notices in any copied or substantially adapted files.
- Model weights and third-party native libraries have separate licenses; audit them independently.
- Never commit GGUF, mmproj, Whisper, embedding, or diffusion model binaries.
- Keep local inference and files on-device by default. Any remote endpoint is opt-in and clearly labelled.
- Do not expose a local API server to the LAN without authentication and an explicit security design.
- Do not claim support for a backend/device until it builds and is tested on the target hardware.

## Feature parity register

| Capability | PRIM target | Required integration / acceptance |
|---|---|---|
| Local text chat | P0 | llama.cpp through llama.rn; streaming, stop, context limits, error recovery |
| Chat history | P0 | durable local conversations, rename/delete/search, migrations |
| GGUF model manager | P0 | browse catalogue, import, download queue, pause/resume/retry/cancel, checksum and file validation |
| Device capability detection | P0 | RAM/storage/ABI/CPU feature reporting; conservative model recommendations |
| Runtime and residency | P0 | explicit load/eject, memory budget, safe unload and one-native-operation-at-a-time rules |
| Vision | P1 | image picker/camera, compatible VLM + matching mmproj, multimodal request path |
| Voice transcription | P1 | whisper.rn, model download/import, permission UX, recording lifecycle and cancellation |
| Documents | P1 | document picker, PDF/text extraction, attachment lifecycle and preview |
| Project knowledge / RAG | P1 | local SQLite, chunking, embeddings, retrieval, project-scoped search |
| Tool calling | P1 | typed registry, calculator/date/device/knowledge tools, bounded tool loop and consent |
| Remote LLM | P1 | opt-in OpenAI-compatible endpoints, streaming, secure credential storage |
| Image generation | P2 | Android native MNN/QNN integration where supported, CPU fallback, progress and gallery |
| Projects/personas | P2 | scoped instructions, conversations and local settings |
| Model residency policies | P2 | lean/balanced/aggressive budgets with visible RAM estimates and safe refusal |
| Local network gateway | P2 | localhost default, auth before LAN exposure, explicit start/stop |
| Sync | P3 | opt-in local-network pairing, encryption, conflict handling and revoke |
| MCP integrations | P3 | explicit server trust, permission-scoped tools, user approval for external actions |
| Speech output / advanced voice | P3 | offline TTS, audio focus, interruption and accessibility |

## Delivery phases

1. **Audit and guardrails** — freeze the current Android foundation, document upstream licenses/dependency boundaries, establish CI and feature register.
2. **Responsive PRIM shell** — preserve HEART; finish compact/standard/expanded layouts, safe areas, keyboard behavior, landscape, font scaling and accessibility.
3. **Local text engine** — integrate llama.rn in an isolated engine adapter; model lifecycle, streaming, stop, context and native crash guards.
4. **Models and persistence** — local DB/store, model import/catalogue/download queue, integrity checks, device-aware recommendations and chat history.
5. **Vision and documents** — attachments, PDF/text extraction, mmproj association and VLM chat.
6. **Speech** — Whisper transcription and microphone lifecycle.
7. **Knowledge and tools** — embeddings, SQLite RAG, projects, tool registry and bounded tool loop.
8. **Remote providers** — opt-in OpenAI-compatible endpoints and secure credential storage.
9. **Image generation** — Android MNN baseline and Qualcomm-specific acceleration only after device/backend validation.
10. **Advanced capabilities** — residency policies, gateway, sync, MCP and speech output.
11. **Release hardening** — automated tests, physical-device matrix, privacy review, signing, release notes and reproducible builds.

## Current baseline (2026-12-24)

- React Native 0.83.1 / TypeScript Android shell exists.
- PRIM visual identity and original Linux HEART renderer are integrated via Android WebView assets.
- A debug APK build has succeeded in GitHub Actions; that proves compilation, not device runtime correctness.
- Chat is still interface-only; model inference, durable history, model management, vision, Whisper, RAG, tools, remote providers and image generation are not yet implemented in PRIM.
- A safety branch `backup/pre-ogam-feature-port-20261224` preserves the current foundation commit before feature migration.

## Definition of done

A feature is complete only when its UI, service, native integration, persistence, error states, tests, privacy behavior and Android build are present. A successful TypeScript check alone is not feature completion. Test at least one lower-memory ARM64 phone and one current flagship ARM64 phone; add emulator checks for compact, expanded, landscape and large-font layouts. Hardware acceleration remains optional and must fall back safely.
