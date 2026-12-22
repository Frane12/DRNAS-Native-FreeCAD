"""Real FreeCAD kernel workflow: sketch constraints, pad, pocket, FCStd round trip.

Run using the native FreeCAD Python runtime (no fake objects):
    PYTHONPATH=/usr/lib/freecad-python3/lib:/usr/share/freecad/Mod /usr/bin/python3 native-workflow.py
For Android, execute inside the original FreeCAD Python interpreter:
    exec(open(path).read(), {"__name__": "__main__"})
This verifies kernel features and local FCStd persistence, not touch or SAF.
"""
import math
import os
from pathlib import Path
import tempfile
import zipfile

import FreeCAD as App
import Part
import Sketcher


def run(mark=print, destination=None):
    original = App.ActiveDocument.Name if App.ActiveDocument else None
    opened = None

    def check(condition, message):
        if not condition:
            raise RuntimeError(message)

    def verify_solid(feature, expected):
        shape = feature.Shape
        check(not shape.isNull(), feature.Name + " is null")
        check(shape.isValid(), feature.Name + " is invalid")
        check(len(shape.Solids) == 1, feature.Name + " must contain one solid")
        check(math.isclose(shape.Volume, expected, rel_tol=1e-8, abs_tol=1e-7),
              "{} volume {} (expected {})".format(feature.Name, shape.Volume, expected))

    def constrained_circle(body, name, radius, elevation):
        sketch = body.newObject("Sketcher::SketchObject", name)
        sketch.Placement.Base = App.Vector(0, 0, elevation)
        sketch.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1),
                                       radius), False)
        sketch.addConstraint(Sketcher.Constraint("Coincident", 0, 3, -1, 1))
        sketch.addConstraint(Sketcher.Constraint("Radius", 0, radius))
        opened.recompute()
        check(sketch.FullyConstrained, name + " must be fully constrained")
        return sketch

    def profile_name(feature):
        profile = feature.Profile
        if isinstance(profile, tuple):
            profile = profile[0]  # Native PropertyLinkSub includes subelement names.
        return profile.Name

    def verify_restored():
        for name, kind in (("DRNASBody", "PartDesign::Body"),
                           ("BaseSketch", "Sketcher::SketchObject"),
                           ("DRNASPad", "PartDesign::Pad"),
                           ("PocketSketch", "Sketcher::SketchObject"),
                           ("DRNASPocket", "PartDesign::Pocket")):
            obj = opened.getObject(name)
            check(obj is not None and obj.TypeId == kind, "missing or incorrect " + name)
        check(opened.BaseSketch.FullyConstrained, "base sketch lost constraints")
        check(opened.PocketSketch.FullyConstrained, "pocket sketch lost constraints")
        check(profile_name(opened.DRNASPad) == "BaseSketch", "pad lost native profile link")
        check(profile_name(opened.DRNASPocket) == "PocketSketch", "pocket lost native profile link")
        check(opened.DRNASBody.Tip.Name == "DRNASPocket", "body lost native tip")
        verify_solid(opened.DRNASPocket, math.pi * 752)

    try:
        # A unique name avoids colliding with an open user model.
        with tempfile.TemporaryDirectory(prefix="drnas-native-workflow-", dir=App.getTempPath()) as directory:
            snapshot = Path(destination) if destination else Path(directory) / "workflow.FCStd"
            check(not snapshot.exists(), "refusing to overwrite an existing FCStd")
            opened = App.newDocument("DRNASWorkflowProbe", hidden=True, temp=True)
            mark("NATIVE_WORKFLOW DOCUMENT")
            body = opened.addObject("PartDesign::Body", "DRNASBody")
            sketch = constrained_circle(body, "BaseSketch", 10.0, 0.0)
            mark("NATIVE_WORKFLOW SKETCH fully constrained")
            pad = body.newObject("PartDesign::Pad", "DRNASPad")
            pad.Profile = sketch
            pad.Length = 8.0
            opened.recompute()
            verify_solid(pad, math.pi * 800)
            mark("NATIVE_WORKFLOW PAD solid volume=" + str(pad.Shape.Volume))
            profile = constrained_circle(body, "PocketSketch", 4.0, 8.0)
            pocket = body.newObject("PartDesign::Pocket", "DRNASPocket")
            pocket.Profile = profile
            pocket.Length = 3.0
            opened.recompute()
            verify_solid(pocket, math.pi * 752)
            mark("NATIVE_WORKFLOW POCKET solid volume=" + str(pocket.Shape.Volume))
            opened.saveAs(str(snapshot))
            check(snapshot.is_file(), "native FCStd save failed")
            with zipfile.ZipFile(snapshot) as archive:
                check(archive.testzip() is None, "corrupt FCStd archive")
                check("Document.xml" in archive.namelist(), "FCStd missing Document.xml")
                check(any(n.endswith(".brp") for n in archive.namelist()),
                      "FCStd missing native BRep payload")
            mark("NATIVE_WORKFLOW SAVE native archive verified")
            App.closeDocument(opened.Name)
            opened = None
            opened = App.openDocument(str(snapshot), hidden=True)
            opened.recompute()
            verify_restored()
            mark("NATIVE_WORKFLOW REOPEN topology and native links verified")
            opened.DRNASPocket.Length = 4.0
            opened.recompute()
            verify_solid(opened.DRNASPocket, math.pi * 736)
            mark("NATIVE_WORKFLOW EDIT recomputed volume=" + str(opened.DRNASPocket.Shape.Volume))
            # Close before temporary snapshot is deleted.
            App.closeDocument(opened.Name)
            opened = None
        mark("NATIVE_WORKFLOW PASS kernel only")
    finally:
        if opened is not None:
            App.closeDocument(opened.Name)
        if original and original in App.listDocuments():
            App.setActiveDocument(original)


if __name__ == "__main__":
    run(destination=os.environ.get("DRNAS_WORKFLOW_KEEP_FCSTD"))
