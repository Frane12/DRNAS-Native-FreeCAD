# ARM64 upgrade delivery gate — 0.3.4-alpha

Verified baseline from the user's saved 0.3.3 APK (not the same as a CI
debug package). SHA256 e9a3b45f3cc45ffaaafe944d7b47d3cb47647fb51332543e645d15df78f5d252;
package org.drnas.freecad.integrated, versionCode 6, versionName 0.3.3-alpha,
minSdk 28; signer certificate SHA256
5a0a1097132a74c2d93ab63dc2d5eeb6904ecd274f6f2d974da263a7526c0daf.
The complete private key cannot be recovered from the APK.

Use the same application ID, increment to versionCode 7, and use the exact
original private key. Set the following repository Actions secrets only
if the owner has recovered the original FreeCAD signing key (not the
Meteo key and not a freshly generated replacement):

- FREECAD_UPGRADE_KEYSTORE_B64: base64 of the original keystore
- FREECAD_UPGRADE_STORE_PASS: original store password
- FREECAD_UPGRADE_KEY_PASS: original key password, if different
- FREECAD_UPGRADE_KEY_ALIAS: original alias, if not androiddebugkey

Do not paste key or password into an issue, commit, attachment or chat.
Trusted feature branch workflow uses env-based signer passwords, a
runner-temp keystore removed on exit, and a verified certificate match.
Ordinary PRs cannot access signing secrets. Incomplete configuration fails
closed. If no key is available, a diagnostic build may be generated but
is labelled DIAGNOSTIC_ONLY, not an update to install over 0.3.3.
Keep prior user models/settings and do not uninstall to make a test work.

The original QtActivity, native FreeCAD C++ runtime, OCCT, Coin3D and
Python are preserved. Native functional test TEST MODEL is opt-in and
must pass on the candidate. Host desktop kernel passed the native workflow
on FreeCAD 1.0; this is not Android acceptance. For prerelease, require:
- actual feature-branch build artifact with package/ABI/version checks,
- UPGRADE_CERTIFICATE_MATCH and independently verified signer,
- on-device TEST MODEL and real Sketcher touch/Pad/Pocket/SAF save/reopen,
- no persistent crash on physical device.
Until then label as diagnostic or evaluation only; do not claim a fully
functional release. Link CI artifact with its source commit for testing.
