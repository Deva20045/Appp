#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
APP="$PWD/app"
KEY="${PULSE_KEY:-$PWD/keys/pulse-upload.p12}"
PASSWORD_FILE="${PULSE_PASSWORD_FILE:-$PWD/keys/password.txt}"
SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
EXPECTED_CERT="41380ada09d0f07a002e44ae55373ba84f6cb2fca257cd120a5f8d57095367b8"

if [[ -n "${JAVA_HOME:-}" ]]; then
  JAVA_BIN="$JAVA_HOME/bin/java"
  JAVAC_BIN="$JAVA_HOME/bin/javac"
else
  JAVA_BIN="$(command -v java || true)"
  JAVAC_BIN="$(command -v javac || true)"
fi
[[ -x "$JAVA_BIN" && -x "$JAVAC_BIN" ]] || { echo 'JDK 17 or newer is required to build the Firebase-enabled APK.' >&2; exit 2; }
JAVA_VERSION=$("$JAVA_BIN" -version 2>&1 | awk -F '"' '/version/{print $2; exit}')
JAVA_MAJOR="${JAVA_VERSION%%.*}"
[[ "$JAVA_MAJOR" =~ ^[0-9]+$ ]] && (( JAVA_MAJOR >= 17 )) || {
  echo "JDK 17 or newer is required (found Java ${JAVA_VERSION:-unknown})." >&2; exit 2;
}
command -v gradle >/dev/null || { echo 'Gradle 8.9+ is required. Open tools/apk in Android Studio or install Gradle.' >&2; exit 2; }
[[ -n "$SDK" && -d "$SDK" ]] || { echo 'Set ANDROID_SDK_ROOT (or ANDROID_HOME) to an Android SDK with platform 35 and Build-Tools.' >&2; exit 2; }
[[ -f "$KEY" ]] || { echo "Original signing key not found: $KEY. Restore it; never generate a replacement." >&2; exit 2; }
[[ -f "$PASSWORD_FILE" ]] || { echo "Signing password file not found: $PASSWORD_FILE." >&2; exit 2; }
[[ -f "$APP/google-services.json" ]] || { echo 'Missing app/google-services.json from the PULSE MBBS Firebase project.' >&2; exit 2; }

# Keep the bundled question bank offline and use exactly the current web payload.
mkdir -p "$APP/src/main/assets"
cp "$PWD/../../index.html" "$APP/src/main/assets/index.html"

KEYTOOL="${JAVA_BIN%/*}/keytool"
[[ -x "$KEYTOOL" ]] || KEYTOOL="$(command -v keytool || true)"
[[ -n "$KEYTOOL" && -x "$KEYTOOL" ]] || { echo 'keytool was not found in the JDK.' >&2; exit 2; }
KEY_CERT=$("$KEYTOOL" -list -v -keystore "$KEY" -storetype PKCS12 \
  -storepass:file "$PASSWORD_FILE" -alias pulsembbs 2>/dev/null \
  | awk -F ': ' '/SHA256:|SHA-256:/{print $2; exit}' | tr -d ': \r\n' | tr '[:upper:]' '[:lower:]')
[[ "$KEY_CERT" == "$EXPECTED_CERT" ]] || {
  echo "Refusing to build: signing certificate does not match the installed PULSE key (got ${KEY_CERT:-none})." >&2
  exit 2
}

export ANDROID_SDK_ROOT="$SDK"
export ANDROID_HOME="$SDK"
gradle --no-daemon --project-dir "$PWD" :app:assembleRelease
BUILT="$APP/build/outputs/apk/release/app-release.apk"
[[ -f "$BUILT" ]] || { echo "Gradle did not produce $BUILT" >&2; exit 2; }

APKSIGNER="$SDK/build-tools/35.0.0/apksigner"
if [[ ! -x "$APKSIGNER" ]]; then
  APKSIGNER="$SDK/build-tools/34.0.0/apksigner"
fi
[[ -x "$APKSIGNER" ]] || { echo 'apksigner not found in Android Build-Tools 34 or 35.' >&2; exit 2; }
"$APKSIGNER" verify --verbose --print-certs "$BUILT"
cp "$BUILT" "$PWD/../../PULSE-MBBS-offline.apk"
if command -v python3 >/dev/null && python3 -c 'import asn1crypto' >/dev/null 2>&1; then
  python3 verify_apk.py "$PWD/../../PULSE-MBBS-offline.apk" \
    --expect-html "$PWD/../../index.html" --expect-cert "$EXPECTED_CERT"
fi
ls -lh "$PWD/../../PULSE-MBBS-offline.apk"
