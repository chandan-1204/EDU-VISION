# 📱 EDU-VISION Mobile Application (Android / iOS)

The EDU-VISION platform is now fully equipped as a cross-platform mobile application powered by **Capacitor 8**.

---

## 🏗️ Architecture & Features

- **Platform**: Native Android Project (`frontend/android/`) with Capacitor runtime.
- **UI & Experience**:
  - Full mobile responsiveness with safe-area insets (`env(safe-area-inset-top)` & `env(safe-area-inset-bottom)`).
  - Native **Mobile Bottom Navigation Bar** for instant switching between:
    - 🏠 **Home (Dashboard)**
    - 🤖 **AI Academic Chatbot**
    - 📝 **Mock Exam & Timer Engine**
    - 📚 **Syllabus & Curriculum Library**
    - 👤 **Student Profile & Settings**
  - Mobile status bar styling, launch splash screen, and responsive keyboard adjustments.
  - Cleartext network traffic enabled in `AndroidManifest.xml` for seamless local development.

---

## 🚀 Quick Start Guide

### 1. Build and Sync Web Assets
Whenever you make updates to the frontend code:
```bash
cd frontend
npm run cap:build
```
*(This automatically runs `vite build` and updates the native Android assets).*

---

### 2. Open in Android Studio
To open the native project in Android Studio:
```bash
cd frontend
npm run cap:open:android
```
*(Or manually open the folder `frontend/android` inside Android Studio).*

---

### 3. Connect to the Backend

Depending on where you are running the mobile app:

| Environment | Backend Address |
|-------------|-----------------|
| **Android Emulator** | `http://10.0.2.2:8000/api/v1` *(Auto-detected by EDU-VISION)* |
| **Physical Android Phone (via WiFi)** | `http://<YOUR_COMPUTER_LOCAL_IP>:8000/api/v1` |
| **Production Cloud Server** | `https://your-domain.com/api/v1` |

> [!TIP]
> **Custom API URL on Device**:
> In the app, you can dynamically override the API URL anytime in `localStorage` under key `edu_vision_custom_api_url` or via the environment variable `VITE_API_URL`.

---

### 4. Build APK (Debug or Release)

#### Option A: Inside Android Studio
1. Open the `frontend/android` folder in Android Studio.
2. Select **Build > Build Bundle(s) / APK(s) > Build APK(s)**.
3. Once completed, click **locate** to find the output `app-debug.apk` and transfer it to any Android device.

#### Option B: Via Command Line (Gradle)
```powershell
cd frontend/android
.\gradlew.bat assembleDebug
```
The generated APK will be placed at:
```
frontend/android/app/build/outputs/apk/debug/app-debug.apk
```

---

## 📂 Project Directory Structure

```
frontend/
├── android/                         <-- Complete Native Android Studio Project
│   ├── app/
│   │   ├── src/main/
│   │   │   ├── AndroidManifest.xml  <-- Permissions, cleartext traffic & app configuration
│   │   │   ├── assets/public/       <-- Compiled offline mobile web bundle
│   │   │   └── res/                 <-- App icons & splash screens
│   │   └── build.gradle             <-- Android app build configuration
│   └── gradlew.bat                  <-- Gradle wrapper script for Windows
├── capacitor.config.ts              <-- Capacitor settings & plugins
└── src/
    ├── components/AppShell.tsx      <-- Mobile bottom navigation bar
    ├── services/api.ts              <-- Emulator & device host detection
    └── index.css                    <-- Mobile safe area & responsive styling
```
