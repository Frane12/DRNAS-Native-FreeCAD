# FCStd overwrite interruption — pinned 0.3.6 characterization
31.12.2026. **Host reproduction PASS (failure path reproduced); device acceptance NOT RUN; fix NOT SHIPPED.** Audit branch starts at exact packaging source `cd8fc3febeae9b2c458d724b807916b99bc55777` for v0.3.6-alpha, not the current main checkout (main differed in the save/verify code at audit time). No production files or APK modified.

## Why this matters
Normal Save in the shipped Qt controller reuses the remembered Android content URI. AndroidSaveBridge invokes FcstdTransfer.writeAndVerify with provider output mode `wt`. The shipped transfer correctly validates the new private snapshot before opening the stream and rejects failed writes, failed close and readback mismatches. It does NOT preserve the prior external file before opening a truncating provider stream. Android documents that output semantics vary by provider: [ContentResolver.openOutputStream](https://developer.android.com/reference/android/content/ContentResolver#openOutputStream(android.net.Uri,%20java.lang.String)). The existing UI warns the destination might be incomplete. No actual user file loss or physical Android device incident is claimed.

The Python serializer writes and fsyncs a private FCStd plus snapshot.json; the current pending registry is process-local. The shipped Qt controller records lastLocalCopy but the inspected save actions do not expose a user-facing restart recovery exporter for that exact retained path. A private retained snapshot is not the same as a recoverable external old version.

## Executed on host
Source files from pinned packaging SHA; OpenJDK 21.0.13.1 (compiler module). The new test seeds two distinct, minimal ZIP fixtures with Document.xml (NOT real editable CAD models); it injects a file-backed provider that opens/truncates the existing destination, writes exactly seven bytes, and then throws. No actual user's files touched.

    FcstdTransfer.java SHA-256 43df56afd919093b7aab99b9185570f0f971ca4f97069b6b222044db9994d433
    FcstdTransferTest.java SHA-256 c00f69937a27f3f62611ca693d10a17024cd26e70abb55c4a2ba9882ccfb1f5d
    FcstdOverwriteInterruptionCharacterization.java SHA-256 ec6e2c11fdcf18bfb225aeead31e4db105df502944c06b9ad99cae62dadb624a

    PASS: FCStd transfer and byte-for-byte readback, silent data loss, revoked permission, write/flush/close failures, snapshot retention
    REPRODUCED: old external=169 bytes -> 7 bytes; transfer failed; new private=169 bytes unchanged and ZIP-readable.

Fixture ZIP byte counts may depend on JDK/version, but the test asserts seven bytes, changed old digest, raised error and intact new bytes. The characterization intentionally expects the vulnerability of the pinned implementation; it must not be a production acceptance gate that requires corrupting an old destination.

Reproduce from repository root with a JDK:
```sh
out=$(mktemp -d)
javac -d "$out" full-gui/qt-activity/android/src/org/drnas/freecad/bootstrap/FcstdTransfer.java \
  full-gui/qt-activity/tests/FcstdTransferTest.java \
  full-gui/qt-activity/tests/FcstdOverwriteInterruptionCharacterization.java
java -cp "$out" org.drnas.freecad.bootstrap.FcstdTransferTest
java -cp "$out" org.drnas.freecad.bootstrap.FcstdOverwriteInterruptionCharacterization
```

## Acceptance for a future fix (not a release claim)
* Before touching an existing content URI, either safely create a verified independent recovery copy of the old bytes plus durable metadata, or choose an explicitly versioned new destination. If prior bytes cannot be read/validated/retained, do not truncate; use a new Save As location. Do not assume rename is atomic across providers.
* Keep the verified new native FCStd snapshot and old recoverable bytes across process interruption. Use fsync and atomic private manifest finalization before starting a destructive provider write; never mark native document clean until new external readback verifies and its existing revision guard still holds.
* Provide a user-visible post-restart recovery list/export action, opening a *new* content URI, not reusing the failed URI. Validate each snapshot and canonical private path. Do not silently overwrite/delete old copies; give user explicit retention/cleanup control. The system picker ACTION_CREATE_DOCUMENT creates a new file rather than overwriting an existing file (see [Android storage docs](https://developer.android.com/training/data-storage/shared/documents-files#create-file)).
* Test revoked read before write, injected open/truncate/write/flush/close/readback failures, process interruption before/after each commit boundary, multiple distinct documents, and recoverability of old and new copies after restart. A failed transfer must leave the native dirty/revision state correct. Check actual provider permission scopes and enforce available storage; if preflight cannot persist the backup, abort before opening external output.
* For actual device proof use two DISPOSABLE real native Pocket models from [existing workflow](android-native-workflow.md): A 3 mm fixture (752π mm³), B 4 mm fixture (736π mm³). First export each via separate Save As, then reopen each through picker after app force-stop/restart, verify feature tree and geometry, and desktop edit/reopen. Do not overwrite any real original for this test. Then run the failure/recovery acceptance with disposable copies on the actual device. This is separate from build/host smoke checks.

Current safe practical evaluation: for a model whose previous file must be preserved, use distinct Save As filenames rather than overwriting with ordinary Save. The code review and host characterization establish a possible provider failure path, not a physical-device failure. Recovery UI and full native/API/device fix remain outstanding.
