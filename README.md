# ECE PhD Research Assistant

**Package ID:** `com.ecephd.researchassistant`  
**Version:** `1.0.0` (Minimum Android 8.0 / API 26, Target API 35)  
**Tagline:** *"Your Daily Companion for Research, Innovation and Technology"*

## Architecture

```
Android APK (Kotlin + Jetpack Compose + Material 3 + Room + DataStore + WorkManager + FCM)
       │
       ▼  HTTPS REST API (GZip, Data Saver / Wi-Fi Only modes)
FastAPI Backend (Python 3.11 + PostgreSQL 16 + Redis 7 + Admin Panel)
       │
       ▼  ETag / Last-Modified + Backoff + SHA-256 Deduplication
Permitted Sources: arXiv · OpenAlex · Crossref · Semantic Scholar · PubMed ·
                   IEEE Spectrum/ComSoc · SemiEngineering · EE Times ·
                   PIB/MeitY · DST · ANRF · CSIR · WikiCFP · PatentsView
```

## Important Build & Environment Notice

This archive contains the **complete, build-ready Android Studio project (`android/`)**, the **complete, tested FastAPI + PostgreSQL backend (`backend/`)**, and **full deployment/signing documentation (`docs/`)**.

Because the offline generation environment does not include the Android SDK, Gradle distribution cache, or outbound internet access to download Maven/Gradle artifacts, **binary `.apk` files are not bundled inside this ZIP**. You can compile both the Debug APK and Signed Release APK on any machine with Android Studio or the Android SDK + JDK 17 using `./build_apk.sh` or `./gradlew assembleDebug` / `./gradlew assembleRelease` (see `docs/ANDROID_BUILD_AND_SIGNING.md`).

## Quick Start

1. **Backend (Local Dev or Docker):**
   - Copy `backend/.env.example` to `backend/.env` and set `ADMIN_API_KEY` (plus optional `AI_PROVIDER` / API keys).
   - Run `cd backend && docker compose up -d --build` (or `uvicorn app.main:app --reload` locally).
   - Open Swagger API docs at `http://localhost:8000/docs`.
   - Run automated tests: `cd backend && python3 -m unittest discover -s tests -v`.
2. **Android APK:**
   - Open `android/` in Android Studio (Ladybug or newer) or run `cd android && ./build_apk.sh`.
   - Install `app/build/outputs/apk/debug/app-debug.apk` or `app/build/outputs/apk/release/app-release.apk` on Android 8.0+ devices.
   - Set your HTTPS backend URL under **Profile → Backend Server Configuration**.

## Documentation Index

- `docs/ANDROID_BUILD_AND_SIGNING.md` — Building Debug & Signed Release APKs, keystore creation, ADB installation.
- `docs/BACKEND_DEPLOYMENT_GUIDE.md` — Cloud hosting, PostgreSQL/Redis, HTTPS, FCM, Admin Panel, backups.
- `docs/API_AND_DATA_SOURCES.md` — REST API endpoints, source registry, credentials, rate limits, and limitations.
- `docs/PRIVACY_POLICY.md` — Privacy policy template and external AI processing disclosure.
- `docs/USER_GUIDE.md` — Scholar guide for Daily Digest, AI Gap Finder, India Fellowships, Data Saver, and Offline Library.
