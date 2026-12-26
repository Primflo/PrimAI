# PRIMAI for Ubuntu / Linux

The Ubuntu/Linux application source is included in this directory.

## Source layout

```
linux/
├── app/
│   ├── prim.py
│   ├── neural-orb/
│   │   ├── prim.html
│   │   └── dist/main.js
│   └── orb-test/
├── assets/
│   └── orb.gif
├── launchers/
│   └── start-prim.sh
└── memory/
    └── .gitkeep
```

## Runtime requirements

- Ubuntu/Linux desktop
- Python 3 with PySide6 and Qt WebEngine
- A local OpenAI-compatible llama.cpp server listening at `http://127.0.0.1:8080`
- The model and multimodal projector files configured for that server

The application entry point is `app/prim.py`. It serves the neural-orb files locally and connects to the local model server.

## Important: machine-specific launcher

The currently committed `launchers/start-prim.sh` reflects the original development machine's paths under `/run/media/prim/Ventoy/AM-Project` and its home-directory runtime. Review and configure those paths before running this launcher on another machine. The source copy in this repository does not include model weights or the llama.cpp runtime.

## Privacy and exclusions

Runtime history, saved memory, settings, and session data are intentionally excluded from Git. The `memory/` directory is recreated by the application as needed.

Do not commit model weights (GGUF/projector files), virtual environments, API keys, local secrets, runtime binaries, logs, caches, or personal conversation data.

## Status

Source files have been committed to the `integration/android-linux` branch. A clean-machine installation and runtime test have not yet been performed.
