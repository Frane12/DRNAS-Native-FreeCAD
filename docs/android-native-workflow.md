# Native PartDesign workflow diagnostic

This is an opt-in kernel regression, not an Android UI or SAF test. It uses
real FreeCAD, Sketcher, PartDesign and OCCT, with two fully constrained
circle sketches, a Pad 8 mm tall and a 3 mm blind Pocket. It verifies
one valid native solid and numerical volume after every operation, saves
a real FCStd archive, checks the ZIP/BRep payload, closes and reopens it,
checks native type/profile/Body Tip links and constraints, edits the
Pocket length to 4 mm, then confirms recomputed volume.

Desktop Debian/Ubuntu reference (adjust FreeCAD library and Mod directories):

    PYTHONPATH=/usr/lib/freecad-python3/lib:/usr/share/freecad/Mod /usr/bin/python3 full-gui/integrated-apk/drnas_native_workflow.py

Optionally use DRNAS_WORKFLOW_KEEP_FCSTD=/path/to/new.FCStd to save the
pre-edit document for manual cross-platform reopening. Existing files are
never overwritten. By default documents are hidden, temporary, and closed.

With the Android diagnostic packaging patch, select **TEST MODEL** once
from the existing FreeCAD diagnostics toolbar, then read the DBG output.
The original native Python runtime executes the same test. A previous
interrupted marker indicates a prior abort, not a pass. Before using the
test, close any active sketch editor or modal dialog. A green build or
passing desktop regression does not imply the Android probe succeeds.

Device manual acceptance gate (same signed APK, existing data retained):

1. New document → activate Part Design → create Body → select XY sketch.
2. Draw and fully constrain a circle of radius 10 at the origin. Test
   rectangle first-corner separately because of prior on-view parameter crash.
3. Close sketch → Pad 8 mm. Select top face and create a second sketch.
   Fully constrain a radius 4 circle at the centre, then Pocket 3 mm.
4. Save via the normal Android command and SAF provider. Close/reopen via
   the original Open command. In FreeCAD, verify Body→Sketch→Pad→Sketch→Pocket
   tree and dimensions persist, edit Pocket depth to 4 mm, and recompute.
5. Check native selection of face, edge and vertex and smooth rotation on
   portrait/landscape, physical phone/tablet, two startup scales, and while
   holding relative RMB with touch arrows. A single tap must rotate once;
   drag moves the floating arrow without rotating.
6. Import the original saved FCStd on desktop FreeCAD and edit/recompute.
   Capture APK ID/version, device model, GPU, logs and FCStd for reproducibility.

Record PASS separately for kernel, native GUI, touch selection/rotation,
SAF persistence, and desktop portability. Do not equate any single success
with all five layers or every workbench.
