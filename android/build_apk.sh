#!/usr/bin/env bash
set -euo pipefail

echo "=== ECE PhD Research Assistant - Android APK Build Script ==="
if [ -z "${ANDROID_HOME:-}" ] && [ -z "${ANDROID_SDK_ROOT:-}" ]; then
  echo "ERROR: ANDROID_HOME or ANDROID_SDK_ROOT is not set. Install Android Studio / Android SDK first."
  exit 1
fi

BACKEND_URL="${ECE_BACKEND_URL:-https://api.example.com/}"
echo "Building Debug APK with default backend URL: $BACKEND_URL"

if [ -x "./gradlew" ]; then
  GRADLE_CMD="./gradlew"
elif command -v gradle >/dev/null 2>&1; then
  GRADLE_CMD="gradle"
else
  echo "ERROR: Neither ./gradlew nor gradle found. Open the android/ folder in Android Studio or run 'gradle wrapper'."
  exit 1
fi

$GRADLE_CMD assembleDebug -PECE_BACKEND_URL="$BACKEND_URL"
echo "Debug APK generated at: app/build/outputs/apk/debug/app-debug.apk"

if [ -f "keystore.properties" ]; then
  echo "keystore.properties detected. Building signed Release APK..."
  $GRADLE_CMD assembleRelease -PECE_BACKEND_URL="$BACKEND_URL"
  echo "Signed Release APK generated at: app/build/outputs/apk/release/app-release.apk"
else
  echo "Skipping Release APK: copy keystore.properties.example to keystore.properties and configure your release keystore."
fi
