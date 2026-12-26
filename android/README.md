# PRIMAI for Android

The Android app and its shared build/workspace configuration are preserved from the existing Android implementation branch.

- Source baseline: `android/complete-feature-port`
- Integration branch: `integration/android-linux`
- App identity: `com.primai`

The Android source has intentionally not been relocated in this preparation commit. Its existing paths and shared root configuration must remain intact so builds are not broken by an unnecessary folder move.

This folder is the documentation entry point for the Android edition. Future structural consolidation should be done as a separate, reviewed change after checking all Gradle, React Native, workspace, and CI references.
