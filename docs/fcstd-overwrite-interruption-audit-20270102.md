# FCStd overwrite interruption — exact 0.3.8 GUI tag
2027-01-02. Host reproduction PASS (failure path reproduced); physical Android acceptance NOT RUN; fix NOT SHIPPED.

Pinned source: v0.3.8-alpha / 79fe9365382a6dd46c8fdabb037d771ec166817c. The previous characterization from b3a5e71d is repeated here against the shipped GUI tag, not the unrelated main smoke build. FcstdTransfer.java, FcstdTransferTest.java, AndroidSaveBridge.java and DrnasDocumentSave.h have no differences from the previously audited 0.3.6 source cd8fc3f. The provider can truncate the existing document on output open; failed transfer does not restore its previous content. This test is intentionally a characterization, not an acceptance test requiring corruption.

OpenJDK 21.0.13.1 — exact source with disposable minimal ZIP fixtures:
```
PASS: FCStd transfer and byte-for-byte readback, silent data loss, revoked permission, write/flush/close failures, snapshot retention
REPRODUCED: old external=169 bytes -> 7 bytes; transfer failed; new private=169 bytes unchanged and ZIP-readable.
```
New test SHA-256: f34756a21199d376447abecee6e7d404beb6849552757c18423c7fcc0ead9bf7.
Reproduce from repository root with a JDK:
```sh
out=$(mktemp -d)
javac -d "$out" full-gui/qt-activity/android/src/org/drnas/freecad/bootstrap/FcstdTransfer.java \
  full-gui/qt-activity/tests/FcstdTransferTest.java \
  full-gui/qt-activity/tests/FcstdOverwriteInterruptionCharacterization.java
java -cp "$out" org.drnas.freecad.bootstrap.FcstdTransferTest
java -cp "$out" org.drnas.freecad.bootstrap.FcstdOverwriteInterruptionCharacterization
```

## Next device test
Use disposable real [geometric fixtures](android-native-workflow.md), never valuable originals.
1. Sketch → Pad → 3 mm Pocket → Save As unique A. Close, New File, open A; document the stage if the application crashes.
2. Change Pocket to 4 mm; Save As unique B. Relaunch; reopen A and B independently through the picker. Verify distinct dimensions, feature trees and volumes (752π and 736π mm³ respectively). Record provider/stage. The direct Alati panel's Log action after relaunch can preserve startup evidence.
3. Check BIM in a separate disposable session. Run deliberate provider failure only on disposable copies after a fix, not real models.

Future fix acceptance requires either a verified, independently readable previous version plus durable recovery metadata before truncation, or a new versioned destination, and user-accessible recovery of the verified new snapshot after process restart. Never mark clean before verified readback and native revision check. More detail: [prior audit and recovery criteria](https://github.com/Frane12/DRNAS-Native-FreeCAD/commit/a375362420a27a97cd261b24ad460f1e1ff1ec3e).

Current practical advice: for an important prior model, Save As under a distinct filename. No user file inspected/modified, no on-phone reproduction or known data loss. No production source, release, or main branch changes.
