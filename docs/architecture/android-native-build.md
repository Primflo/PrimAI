# Android native wrapper

The React Native Android application uses the native project under `apps/android/android`.

- React Native version: 0.83.1.
- Android application ID: `com.primai`.
- Minimum Android SDK: 24.
- Compile/target SDK: 36.
- JavaScript engine: Hermes.
- Architectures: ARM64 and ARMv7 for device builds, plus x86_64 for emulator testing.
- The original Linux HEART renderer is kept in `app/src/main/assets/prim-heart` and loaded by the React Native WebView using `file:///android_asset/prim-heart/prim.html`.
- Debug builds allow cleartext traffic for the local Metro development server. Release manifest configuration disables cleartext traffic.
- The debug APK is produced by GitHub Actions and uploaded as the `prim-android-debug` artifact.

To build locally, install Node.js 22, JDK 17, Android SDK platform 36, build-tools 36.0.0, NDK 27.1.12297006 and CMake 3.22.1. Then run:

```sh
cd apps/android
npm install
npm run typecheck
cd android
chmod +x gradlew
./gradlew :app:assembleDebug
```

The debug APK output is `apps/android/android/app/build/outputs/apk/debug/app-debug.apk`.

This is the native app shell and interface milestone. Local inference and persistent chat features are integrated in later phases.
