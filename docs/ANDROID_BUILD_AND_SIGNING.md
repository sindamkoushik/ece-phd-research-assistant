# Android Build, Release Signing & Installation Guide

## 1. Prerequisites
- **Android Studio** (Koala / Ladybug or newer) OR **Android Command-Line Tools** with SDK Platform 35 and Build-Tools 35.0.0.
- **JDK 17** (`java -version`).
- Internet connection on the build machine to download Gradle and Maven dependencies on first build.

## 2. Optional Firebase Push Notifications Setup
1. Create a Firebase project and register Android app `com.ecephd.researchassistant`.
2. Download `google-services.json` and place it at `android/app/google-services.json`.
3. `app/build.gradle.kts` automatically detects `google-services.json` and applies the Google Services plugin.

## 3. Generate a Release Signing Keystore (One-Time)
Never commit `.jks` files or `keystore.properties` to Git or distribute them in ZIP archives.
```bash
keytool -genkeypair -v \
  -keystore ~/ece-phd-release.jks \
  -alias ece-phd-release \
  -keyalg RSA -keysize 2048 -validity 10000
```
Copy `android/keystore.properties.example` to `android/keystore.properties` and enter your keystore path and passwords.

## 4. Build Debug & Signed Release APKs
From the `android/` directory:
```bash
# Option A: Using the helper script (injects your production HTTPS backend URL)
export ECE_BACKEND_URL="https://api.yourdomain.org/"
chmod +x build_apk.sh
./build_apk.sh

# Option B: Direct Gradle commands (after opening in Android Studio or generating wrapper)
./gradlew assembleDebug -PECE_BACKEND_URL="https://api.yourdomain.org/"
./gradlew assembleRelease -PECE_BACKEND_URL="https://api.yourdomain.org/"
```

Output paths:
- Debug APK: `android/app/build/outputs/apk/debug/app-debug.apk`
- Signed Release APK: `android/app/build/outputs/apk/release/app-release.apk`

## 5. Verify & Install on an Android Smartphone
```bash
# Verify APK signature (Release)
apksigner verify --verbose android/app/build/outputs/apk/release/app-release.apk

# Install via USB debugging (Android 8.0 / API 26+)
adb install -r android/app/build/outputs/apk/release/app-release.apk
```
To sideload manually, transfer the `.apk` to the phone, enable **Install unknown apps** for your file manager, and tap the APK to install.
