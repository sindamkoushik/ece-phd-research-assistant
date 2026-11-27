# Privacy Policy Template — ECE PhD Research Assistant

**Effective Date:** Configurable upon deployment  
**Application:** ECE PhD Research Assistant (`com.ecephd.researchassistant`)

## 1. Minimal Data Collection
- You can use the application without creating an account.
- Research areas, custom keywords, theme preferences, bookmarks, and personal research notes are stored locally on your Android device using Room Database and DataStore.
- If you enable optional cloud synchronization or push notifications, only your configured research preferences, saved alert terms, and Firebase Cloud Messaging (FCM) device token are transmitted over HTTPS to your configured backend server.

## 2. External AI Services Disclosure
- Queries submitted to the **AI Research Assistant**, **AI Research Gap Finder**, or **Paper Comparison** modules are processed by your backend server and—when an external AI provider (`Gemini`, `OpenAI`, or `Anthropic`) is configured by the server administrator—forwarded to that provider's API.
- Do not submit confidential unpublished manuscripts, proprietary chip designs, or sensitive personal data into external AI prompts unless permitted by your institution.

## 3. Permissions Used
- `INTERNET` and `ACCESS_NETWORK_STATE`: Required to fetch updates over Wi-Fi or mobile data and to enforce Data Saver / Wi-Fi Only modes.
- `POST_NOTIFICATIONS`: Optional permission on Android 13+ for research alerts and conference deadline reminders.

## 4. Data Retention & Deletion
- Local bookmarks and notes remain on your device until you delete them or uninstall the app.
- Server-side alerts and preferences can be deleted at any time via the API or by contacting your backend administrator.
