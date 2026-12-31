"""Regression tests for staging pinned FreeCAD BIM/Draft source.

These test Python control flow, not Android native GUI operation.
"""
import ast
import builtins
from pathlib import Path
import runpy
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PATCHES = runpy.run_path(str(ROOT / "full-gui/integrated-apk/stage-bim-resources.py"))


class AndroidBimDependencyTests(unittest.TestCase):
    def patch_text(self, original, fn, **kw):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "target.py"
            p.write_text(original)
            PATCHES[fn](p, **kw)
            return p.read_text()

    def test_bim_trace_preserves_failure_even_if_logging_fails(self):
        source = """class BIMWorkbench(Workbench):
    def Initialize(self):
        raise failure
    def Activated(self):
        return 42
    def Deactivated(self):
        raise failure
"""
        namespace = dict(Workbench=object, failure=ImportError('missing BIM module'))
        exec(self.patch_text(source, 'instrument_bim_initgui'), namespace)
        wb = namespace['BIMWorkbench']()
        log = []
        runtime = types.SimpleNamespace(_drnas_mark=log.append)
        with patch.dict('sys.modules', drnas_android_runtime=runtime):
            self.assertEqual(wb.Activated(), 42)
            self.assertEqual(log, [])
            with self.assertRaises(ImportError) as err:
                wb.Initialize()
            self.assertIs(err.exception, namespace['failure'])
            self.assertIn('BIM Initialize failed\nTraceback', log[0])
            self.assertIn('ImportError: missing BIM module', log[0])
            with patch.object(runtime, '_drnas_mark', side_effect=OSError):
                with self.assertRaises(ImportError) as err:
                    wb.Deactivated()
                self.assertIs(err.exception, namespace['failure'])

    def test_icon_provider_optional_but_transitive_import_error_not_hidden(self):
        original = ('import TechDrawGui  # For TechDraw_TreePageUnsync.svg\n'
                    'metadata = {"Pixmap": "TechDraw_TreePageUnsync",}\n')
        text = self.patch_text(original, "adapt_optional_draft_techdraw")
        real_import = builtins.__import__
        for mode, icon in (("absent", "Draft_2DShapeView"),
                           ("present", "TechDraw_TreePageUnsync"),
                           ("broken", None)):
            def audited_import(name, *args, **kwargs):
                if name == "TechDrawGui":
                    if mode == "present":
                        return types.ModuleType("TechDrawGui")
                    raise ModuleNotFoundError("missing", name=(
                        "TechDrawGui" if mode == "absent" else "unexpected_native_dep"))
                return real_import(name, *args, **kwargs)
            namespace = {"__builtins__": dict(vars(builtins), __import__=audited_import)}
            if mode == "broken":
                with self.assertRaises(ModuleNotFoundError) as err:
                    exec(text, namespace)
                self.assertEqual(err.exception.name, "unexpected_native_dep")
            else:
                exec(text, namespace)
                self.assertEqual(namespace["metadata"]["Pixmap"], icon)

    def test_only_optional_ifc_updater_needs_packaging_and_addonmanager(self):
        original = (
            'from packaging.version import Version\n'
            'from addonmanager_utilities import create_pip_call\n'
            'class IFC_UpdateIOS:\n'
            '    def Activated(self):\n'
            '        """Shows the updater UI"""\n'
            '        return Version("1.0")\n'
            '    def run_pip(self, args):\n'
            '        import addonmanager_utilities as utils\n'
            '        cmd = create_pip_call(args)\n'
            '        return cmd\n'
            '    def get_current_version(self):\n'
            '        from packaging.version import InvalidVersion\n'
            '        return Version("1.0")\n'
        )
        text = self.patch_text(original, "defer_optional_ifc_updater_dependencies")
        module = ast.parse(text)
        self.assertFalse(any(isinstance(i, (ast.Import, ast.ImportFrom)) for i in module.body))
        real_import = builtins.__import__
        def audited_import(name, *args, **kwargs):
            if name in {"packaging.version", "addonmanager_utilities"}:
                raise ModuleNotFoundError("optional module missing", name=name)
            return real_import(name, *args, **kwargs)
        namespace = {"__builtins__": dict(vars(builtins), __import__=audited_import)}
        exec(text, namespace)  # Ordinary BIM initialization has no dependency.
        updater = namespace["IFC_UpdateIOS"]()
        with self.assertRaises(ModuleNotFoundError) as exc:
            updater.Activated()
        self.assertEqual(exc.exception.name, "packaging.version")
        with self.assertRaises(ModuleNotFoundError) as exc:
            updater.run_pip([])
        self.assertEqual(exc.exception.name, "addonmanager_utilities")
        with self.assertRaises(ModuleNotFoundError) as exc:
            updater.get_current_version()
        self.assertEqual(exc.exception.name, "packaging.version")

    def test_both_gui_observer_definitions_install_once_without_reload(self):
        for working_plane in (True, False):
            with self.subTest(working_plane=working_plane):
                marker = ("# View observer code to update the Draft Tray:\n"
                          if working_plane else "# Based on view observer code to update the Draft Tray.\n")
                required = "_view_observer_start" if working_plane else "_view_observer_setup"
                original = (
                    marker + "if FreeCAD.GuiUp:\n"
                    "    _view_observer_active = False\n"
                    f"    def {required}():\n"
                    "        global _view_observer_active\n"
                    "        _view_observer_active = True\n"
                )
                if working_plane:
                    original += ("\n\n# Compatibility function (v1.0, 2023):\n"
                                 "def getPlacementFromPoints(points):\n"
                                 "    return points\n")
                text = self.patch_text(original, "make_view_observer_gui_ready",
                                       working_plane=working_plane)
                app = types.SimpleNamespace(GuiUp=False)
                ns = {"FreeCAD": app}
                exec(text, ns)
                self.assertNotIn(required, ns)
                with self.assertRaisesRegex(RuntimeError, "GUI is required"):
                    ns["_drnas_ensure_view_observer"]()
                app.GuiUp = True
                ns["_drnas_ensure_view_observer"]()
                original_cb = ns[required]
                original_cb()
                self.assertTrue(ns["_view_observer_active"])
                ns["_drnas_ensure_view_observer"]()
                self.assertIs(ns[required], original_cb)
                self.assertTrue(ns["_view_observer_active"])

    def test_activation_only_installs_missing_gui_hooks(self):
        old = (
            "def activate():\n"
            '        if hasattr(WorkingPlane, "_view_observer_start"):\n'
            '            WorkingPlane._view_observer_start()\n'
        )
        text = self.patch_text(old, "ensure_view_observers_on_activation")
        calls = []
        plane = types.SimpleNamespace()
        grid = types.SimpleNamespace()
        def install_plane():
            calls.append("install_plane")
            plane._view_observer_start = lambda: calls.append("start_plane")
        def install_grid():
            calls.append("install_grid")
            grid._view_observer_setup = lambda: None
        plane._drnas_ensure_view_observer = install_plane
        grid._drnas_ensure_view_observer = install_grid
        ns={"WorkingPlane":plane,"grid_observer":grid}
        exec(text, ns)
        ns["activate"]()
        ns["activate"]()
        self.assertEqual(calls, ["install_plane","install_grid","start_plane","start_plane"])

    def test_cpp_measure_keeps_real_import_frame_and_crash_guards(self):
        cpp = (ROOT / 'full-gui/qt-activity/IntegratedGui.cpp').read_text()
        self.assertIn('value(measureAutoKey, true).toBool()', cpp)
        self.assertIn('&& *framePresented', cpp)
        self.assertIn('import MeasureGui\\n', cpp)
        self.assertIn("{'Std_Measure', 'Std_MassProperties'} - set(Gui.listCommands())", cpp)
        self.assertIn('MEASURE_BOOT SAFE_SKIP', cpp)
        self.assertIn('measureAction->setChecked(false);', cpp)


if __name__ == '__main__':
    unittest.main()
