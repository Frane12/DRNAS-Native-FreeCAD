#!/usr/bin/env bash
# New owner-authorized 0.3.4 signing lineage; cannot upgrade the 0.3.3 signer.
# Never put signing keys in the repository or artifact.
set -euo pipefail
aligned=${1:?aligned APK}; apk=${2:?destination APK}; status=${3:?signing receipt}
sdk="${ANDROID_HOME:?}/build-tools/35.0.0"
expected=96a794688fcb0d5ad48118ac75485a7b4654dde980e69bdb310a00d01a8a9f14
work="$(mktemp -d "${RUNNER_TEMP:-/tmp}/drnas-freecad-sign.XXXXXXXX")"
chmod 700 "$work"
trap 'rm -rf -- "$work"' EXIT
rm -f -- "$status" "$apk"
key_b64="${FREECAD_RELEASE_KEYSTORE_B64:-}"
store="${FREECAD_RELEASE_STORE_PASS:-}"
if [[ -n "$key_b64" || -n "$store" || -n "${FREECAD_RELEASE_KEY_PASS:-}" || -n "${FREECAD_RELEASE_KEY_ALIAS:-}" ]]; then
    [[ -n "$key_b64" && -n "$store" ]] || { echo 'Missing FreeCAD release signing credentials; refusing partial signing configuration.' >&2; exit 1; }
    # Keep private material in process environment / runner temp only.
    umask 077
    printf '%s' "$key_b64" | base64 --decode > "$work/key.p12"
    export FREECAD_RELEASE_KEY_PASS="${FREECAD_RELEASE_KEY_PASS:-$store}"
    "$sdk/apksigner" sign --ks "$work/key.p12" --ks-type PKCS12 \
      --ks-key-alias "${FREECAD_RELEASE_KEY_ALIAS:-drnasfreecad}" \
      --ks-pass env:FREECAD_RELEASE_STORE_PASS --key-pass env:FREECAD_RELEASE_KEY_PASS \
      --out "$work/signed.apk" "$aligned"
    cert="$("$sdk/apksigner" verify --print-certs "$work/signed.apk" | awk '/^Signer #[0-9]+ certificate SHA-256 digest:/ {print tolower($NF)}')"
    [[ "$cert" == "$expected" ]] || { echo 'Release certificate mismatch: refusing release candidate.' >&2; exit 1; }
    mv "$work/signed.apk" "$apk"
    printf 'NEW_RELEASE_CERTIFICATE_MATCH\nNOT_AN_UPDATE_TO_0.3.3\npackage=org.drnas.freecad.integrated\ncertificate_sha256=%s\n' "$expected" > "$status"
else
    # Deliberately separate diagnostic signing, never labelled upgrade-ready.
    # Do NOT modify or replace a retained Android debug keystore.
    key="$HOME/.android/debug.keystore"
    if [[ ! -f "$key" ]]; then
        key="$work/diagnostic.jks"
        keytool -genkeypair -noprompt -keystore "$key" -alias androiddebugkey \
          -storepass android -keypass android -keyalg RSA -keysize 2048 -validity 10000 \
          -dname "CN=DRNAS Android Debug,O=DRNAS,C=HR" >/dev/null
    fi
    "$sdk/apksigner" sign --ks "$key" --ks-key-alias androiddebugkey \
      --ks-pass pass:android --key-pass pass:android --out "$work/signed.apk" "$aligned"
    "$sdk/apksigner" verify "$work/signed.apk"
    mv "$work/signed.apk" "$apk"
    printf 'DIAGNOSTIC_ONLY_NO_RELEASE_KEY\nDO_NOT_INSTALL_OVER_0.3.3\n' > "$status"
    echo 'New permanent FreeCAD key not configured. APK is a diagnostic build, not a release.'
fi
