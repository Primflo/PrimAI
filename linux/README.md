# PRIMAI for Ubuntu / Linux

This folder is reserved for the separate Ubuntu/Linux edition. The application source is not included yet.

## Planned source layout

    linux/
    ├── app/
    │   ├── prim.py
    │   └── neural-orb/
    ├── launchers/
    │   └── start-prim.sh
    ├── memory/
    ├── requirements.txt
    └── README.md

The current local source is on the user's Ubuntu/Ventoy drive, not in this GitHub repository. Copy the actual source into this folder from that machine before treating the Linux edition as uploaded or complete.

## Runtime and privacy exclusions

Do not commit:
- Model weight files (GGUF and projector files)
- Python virtual environments
- Local secrets, API keys, or machine-specific configuration
- llama.cpp runtime/build binaries
- Python bytecode, `__pycache__`, temporary files, logs, or generated caches

Keep model/runtime downloads external to the source repository and document expected local paths/configuration without embedding machine-specific secrets.
