# PULSE MBBS — Android app and optional private sync

`PULSE-MBBS-offline.apk` is an offline-first Android app. All subjects, questions,
fonts and screens are bundled in `assets/index.html`; study and local progress
continue to work without a connection. Google sign-in is optional and appears
only in the Android app's Settings. When signed in and online, the native Firebase
SDK syncs the user's progress to Firestore. The WebView itself remains network
blocked.

Package: `com.deva20045.pulsembbs` · current source release: **1.7 / versionCode 8**.
The app requests `INTERNET` only for native Firebase Authentication/Firestore,
plus the existing `VIBRATE` and `ACCESS_NETWORK_STATE` permissions.

## Firebase setup

The Android app configuration is in `app/google-services.json` for Firebase project
`pulse-mbbs`. Google sign-in uses the public Web client ID configured in
`MainActivity.java`; never put a Web client **secret** in the app or repository.

Enable the Google provider in Firebase Authentication, register the release
certificate SHA-1/SHA-256 on the Android app, and create Cloud Firestore. In
Firestore's **Rules** tab, publish the contents of `firestore.rules`:

```text
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /users/{userId}/progress/current {
      allow read, write: if request.auth != null && request.auth.uid == userId;
    }
  }
}
```

This rule allows a signed-in user to access only their own document at
`users/{uid}/progress/current`. Default-deny production rules are also safe, but
sync will return a permission error until the owner-only rule above is published.
The Firebase project owner can administer the project and its data; this is
account-restricted cloud storage, not end-to-end encryption.

Progress stays local unless the user signs in. On first sign-in, an empty cloud is
initialized from the current device; an empty new device restores the cloud copy.
If both copies changed independently, the app asks whether to use the cloud copy or
replace it with this device's copy—there is no silent overwrite. Later edits sync
after a short debounce; the app also refreshes when reopened or online, listens for changes while open, and retries network failures. **Sync now** is available in Settings. Cloud payloads are
gzipped and fingerprinted. A failed/offline sync never blocks studying or changes
the local backup. A cloud payload too large for one Firestore document is rejected
with a message; the user's local progress remains intact and can still be exported.

The app uses Firestore on Firebase's Spark plan. Do not switch the project to Blaze
or enable paid services for this feature. Free-tier quotas can change; see Firebase's
current pricing and Firestore quota pages.

## Build an installable APK

This release now uses Firebase Android libraries, so use Gradle (not the old
standalone `javac`/`d8` script). Requirements: JDK 17, Gradle 8.9 or newer, Android
SDK platform 35 and Build-Tools 34 or 35, plus access to Google's Maven repository
for the first dependency download.

The signing key is intentionally not committed. Restore the **original**
`tools/apk/keys/pulse-upload.p12` and `tools/apk/keys/password.txt` before building.
The build script checks that the certificate matches the existing app and fails
rather than generating a replacement key. Never re-sign with a different key: that
would prevent an in-place update and could lose local progress.

```bash
cd tools/apk
# Optional: export PULSE_KEY=/secure/path/pulse-upload.p12
# Optional: export PULSE_PASSWORD_FILE=/secure/path/password.txt
# ANDROID_SDK_ROOT should point to the installed SDK.
./build.sh
```

The output is `PULSE-MBBS-offline.apk` in the repository root. It is version 1.7 /
code 8, so it upgrades 1.6 and earlier versions in place when signed with the original key. The source
manifest and the build use the same version.

## Study continuity and personal edits

Home and subject Continue point to the next unfinished unit after completion; a
completed unit is not advertised as having questions left. Saved quiz positions,
fill drafts, matching selections and flashcard flips resume after reopening. The
latest quiz or flashcard session is preferred when both are saved; the other is
still available on Home. Personal edits update the displayed question immediately,
including after an answer or in results; recorded answers and scores stay unchanged.

## Progress backups

Settings → **Download progress backup** creates a JSON file. Settings → **Restore
from backup** imports it. Backups remain useful even with cloud sync: they are a
portable copy controlled by the user. Sign-out does not delete either local progress
or the Firestore copy.

## Verification caveat for this source change

Headless JavaScript syntax and assembly checks can run without the Android toolchain.
A real APK build requires the JDK, Gradle, Android SDK, Firebase dependencies and the
original signing files above. No emulator or physical-device test is claimed until
one is run.

## Build using existing Appp repository secrets (no local key needed)

`.github/workflows/android-release.yml` installs JDK/Gradle/Android SDK on the
GitHub-hosted runner and restores the original key using the repository Actions
secrets `PULSE_SIGNING_KEY_B64` and `PULSE_SIGNING_PASSWORD`. Secret values are
never needed in chat or the local checkout. Lack of permission to list secrets
through an integration does not mean they are missing; the workflow checks them.

Pushes with relevant changes to `arena/**` trigger the build, or dispatch the
workflow for the current branch. It checks source/web consistency, signs, verifies
certificate/package/version and exact embedded HTML, removes runner signing
files, commits only the verified APK to that same branch, and uploads an artifact.
Do not generate new signing material or change `com.deva20045.pulsembbs`.
