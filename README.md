# PRIM

**PRIM** is a local-first personal AI assistant, developed as two separate platform applications: Ubuntu/Linux desktop and Android.

> Dark graphite interface · neon-red identity · HEART orb · local model control

## Downloads

| Platform | Download | Package |
|---|---|---|
| **Ubuntu / Linux** | [Latest Linux package](https://github.com/Primflo/PrimAI/releases/tag/linux-latest) | Source bundle (.tar.gz); requires local Python/Qt, llama.cpp and model files |
| **Android** | [Latest Android APK](https://github.com/Primflo/PrimAI/releases/tag/android-latest) | Android debug APK for testing |

GitHub Releases are the official download location. This repository is private, so you must be signed in with an account that has repository access.

## Ubuntu / Linux installation

1. Download prim-linux-source.tar.gz from the [Linux release](https://github.com/Primflo/PrimAI/releases/tag/linux-latest).
2. Extract the archive:

   ```bash
   tar -xzf prim-linux-source.tar.gz
   cd linux
   ```
3. Install the system packages:

   ```bash
   sudo apt update
   sudo apt install -y python3 python3-venv python3-pip build-essential cmake git curl
   ```
4. Create a Python environment and install the Qt dependencies:

   ```bash
   python3 -m venv ~/.venvs/prim
   source ~/.venvs/prim/bin/activate
   pip install --upgrade pip
   pip install PySide6
   ```
5. Build or install llama.cpp so its server executable is available at:
   ~/AM-Project-runtime/llama.cpp/build/bin/llama-server.
6. Start PRIM with:

   ```bash
   python app/prim.py
   ```
7. In PRIM Settings, choose the AI Main Model and, when needed, the Projection Model (.gguf files). Model files and the llama.cpp runtime are **not included** in the source package.

**Linux package note:** the release is a portable source bundle, not a self-contained AppImage or DEB installer. The launcher in the source tree is configured for the original development machine; use the manual launch steps above on a different computer.

## Android installation

1. Download app-debug.apk from the [Android release](https://github.com/Primflo/PrimAI/releases/tag/android-latest).
2. Transfer the APK to your Android device and open it.
3. If Android asks, allow installation from the file manager/browser you used.
4. Open PRIM after installation.

The APK is a debug/testing build, not a Play Store production release. You need access to this private GitHub repository to download it.

## Platform details

- **Linux:** Python, PySide6 and Qt WebEngine desktop application. Connects to a local llama.cpp server at 127.0.0.1:8080.
- **Android:** React Native Android application with its own native inference integration and build workflow.
- Platform-specific code remains separated. Linux changes do not modify the Android application.

## Model files and privacy

- Model weights (GGUF), projector files and llama.cpp binaries are not bundled.
- Choose model files that your hardware can run and review each model's licence separately.
- Local chat history, settings and runtime memory are stored on the device and are not included in release packages.

## Source and build status

- Linux source: [linux/](https://github.com/Primflo/PrimAI/tree/integration/android-linux/linux)
- Android source: [apps/android/](https://github.com/Primflo/PrimAI/tree/integration/android-linux/apps/android)
- Linux packaging workflow: [GitHub Actions](https://github.com/Primflo/PrimAI/actions/workflows/linux-package.yml)
- Android APK workflow: [GitHub Actions](https://github.com/Primflo/PrimAI/actions/workflows/android-rn-apk.yml)

The Linux and Android release assets are built separately. The Linux archive contains source code and installation instructions; the Android release contains the APK.
