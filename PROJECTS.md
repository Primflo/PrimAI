# PRIMAI — Project layout

This branch is the integration workspace for the Android and Ubuntu/Linux editions of PRIMAI.

## Android
The existing Android application is preserved from the `android/complete-feature-port` branch. Its current source and shared workspace/build configuration remain at their existing repository paths; they are not copied or moved in this preparation step.

See [android/README.md](android/README.md).

## Ubuntu / Linux
The Linux application is a separate Python + PySide6 project. Its source has not yet been added to this repository because it currently resides on the user's Ubuntu/Ventoy drive.

See [linux/README.md](linux/README.md).

## Repository hygiene
Do not commit model weights, virtual environments, local credentials, runtime binaries, generated caches, or temporary files. Keep large model assets outside Git (or use Git LFS only if explicitly chosen).
