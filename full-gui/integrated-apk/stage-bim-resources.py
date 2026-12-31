#!/usr/bin/env python3
"""Stage upstream FreeCAD Python modules and their Android-compatible Qt resources."""
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

SUFFIXES = {'.py', '.ui', '.svg', '.png', '.jpg', '.jpeg', '.gif', '.xpm',
            '.ico', '.qss', '.yaml', '.yml', '.json', '.qm', '.xml', '.csv',
            '.ttf', '.otf', '.txt', '.qrc', '.dat', '.FCMat', '.html', '.css'}
SKIP = {'__pycache__', 'tests', 'test', 'Tests', 'Test'}
REQUIRED = {'Mod/BIM/InitGui.py', 'Mod/BIM/ArchSql.py', 'Mod/BIM/generated_sql_parser.py',
            'Mod/BIM/ArchMaterial.py', 'Mod/BIM/ArchWall.py',
            'Mod/BIM/ArchWindow.py', 'Mod/BIM/ArchComponent.py',
            'Mod/BIM/Arch_rc.py', 'Mod/Draft/Draft.py',
            'Mod/Draft/Draft_rc.py', 'Mod/Draft/WorkingPlane.py',
            'Mod/Draft/draftutils/params.py', 'lib/lazy_loader/lazy_loader.py',
            'Mod/Show/__init__.py', 'Mod/Show/mTempoVis.py', 'Mod/Show/SceneDetails/Camera.py',
            'Mod/Help/InitGui.py', 'Mod/Help/Help_rc.py', 'Mod/Help/dlgPreferencesHelp.ui',
            'Mod/Help/default.css', 'Mod/Tux/InitGui.py', 'Mod/Tux/Tux_rc.py',
            'Mod/Tux/NavigationIndicatorGui.py', 'Mod/Tux/PersistentToolbarsGui.py'}


def copy_scripts(source, destination):
    if not source.is_dir():
        raise SystemExit(f'Missing pinned upstream resource directory: {source}')
    count = 0
    for file in sorted(source.rglob('*')):
        relative = file.relative_to(source)
        if (not file.is_file() or file.is_symlink() or file.suffix not in SUFFIXES
                or any(p.startswith('.') or p in SKIP for p in relative.parts)):
            continue
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, target)
        count += 1
    return count


def compile_resources(rcc, directory, name):
    manifest = directory / 'Resources' / (name + '.qrc')
    tree = ET.parse(manifest)
    for group in tree.findall('qresource'):
        aliases = {}
        for entry in group.findall('file'):
            alias = entry.get('alias', entry.text)
            if alias in aliases:
                previous = aliases[alias]
                if entry.text != previous.text or entry.attrib != previous.attrib:
                    raise ValueError(f'Conflicting resource alias {alias} in {manifest}')
                group.remove(entry)
            else:
                aliases[alias] = entry
    # Upstream lists its Swedish translation twice. Normalize only the staged copy.
    tree.write(manifest, encoding='utf-8')
    output = directory / (name + '_rc.py')
    # Host rcc defaults to zstd; Android QtCore supports zlib.
    subprocess.run([str(rcc), '--no-zstd', '--compress-algo', 'zlib',
                    '-g', 'python', '-o', str(output), str(manifest)], check=True)
    compile(output.read_bytes(), str(output), 'exec')



def _replace_once(source, old, new, label):
    if source.count(old) != 1:
        raise SystemExit(f'Unexpected upstream {label} contract; refusing blind patch')
    return source.replace(old, new, 1)


def _write_checked(path, text):
    compile(text, str(path), 'exec')
    path.write_text(text, encoding='utf-8')


def adapt_optional_draft_techdraw(path):
    """Decouple the optional icon provider from unrelated Draft/BIM startup.

    The projection operation itself can still require real native TechDraw;
    preserve that error on invocation rather than pretending it is supported.
    """
    text = path.read_text(encoding='utf-8')
    text = _replace_once(text, 'import TechDrawGui  # For TechDraw_TreePageUnsync.svg\n',
        'try:\n'
        '    import TechDrawGui  # Original optional icon provider\n'
        'except ModuleNotFoundError as exc:\n'
        '    if exc.name != "TechDrawGui":\n'
        '        raise\n'
        '    # Android package currently has no TechDraw workbench. Use the actual\n'
        '    # Draft 2D projection icon; do not replace the geometry command.\n'
        '    _drnas_shape2d_update_icon = "Draft_2DShapeView"\n'
        'else:\n'
        '    _drnas_shape2d_update_icon = "TechDraw_TreePageUnsync"\n',
        'Draft optional TechDraw icon')
    text = _replace_once(text, '"Pixmap": "TechDraw_TreePageUnsync",',
                        '"Pixmap": _drnas_shape2d_update_icon,', 'Draft update icon')
    _write_checked(path, text)


def defer_optional_ifc_updater_dependencies(path):
    """The optional IFC installer must not prevent ordinary BIM activation."""
    text = path.read_text(encoding='utf-8')
    text = _replace_once(text, 'from packaging.version import Version\n', '',
                        'IFC version helper')
    text = _replace_once(text, 'from addonmanager_utilities import create_pip_call\n', '',
                        'IFC AddonManager helper')
    text = _replace_once(text, '        """Shows the updater UI"""\n',
        '        """Shows the updater UI"""\n\n'
        '        # Only the optional IFC updater needs this pure-Python dependency.\n'
        '        # Missing modules report their genuine import error when invoked.\n'
        '        from packaging.version import Version\n', 'IFC updater action')
    text = _replace_once(text, '        from packaging.version import InvalidVersion\n',
                        '        from packaging.version import Version, InvalidVersion\n',
                        'IFC current-version validation')
    text = _replace_once(text, '        cmd = create_pip_call(args)\n',
                        '        cmd = utils.create_pip_call(args)\n', 'IFC pip call')
    _write_checked(path, text)


def make_view_observer_gui_ready(path, *, working_plane):
    """Keep the original Qt callbacks, but install missing GUI-only definitions lazily.

    No module reload: WorkingPlane classes/instances and existing connected
    observer state must not be reset if an App-side import occurred first.
    """
    text = path.read_text(encoding='utf-8')
    start = ('# View observer code to update the Draft Tray:\nif FreeCAD.GuiUp:\n'
             if working_plane else
             '# Based on view observer code to update the Draft Tray.\nif FreeCAD.GuiUp:\n')
    end = ('\n\n# Compatibility function (v1.0, 2023):\ndef getPlacementFromPoints(points):' if working_plane else None)
    if text.count(start) != 1:
        raise SystemExit(f'Unexpected observer setup contract in {path}')
    prefix, block = text.split(start, 1)
    if end:
        if block.count(end) != 1:
            raise SystemExit(f'Unexpected WorkingPlane observer end in {path}')
        block, suffix = block.split(end, 1)
        suffix = end + suffix
    else:
        suffix = ''
    required = '_view_observer_start' if working_plane else '_view_observer_setup'
    names = (('QtWidgets', 'ToDo', '_update_gui', '_view_observer_callback',
              '_view_observer_active', '_view_observer_start', '_view_observer_stop')
             if working_plane else
             ('FreeCADGui', 'QtWidgets', 'gui_utils', 'ToDo', '_update_grid_gui',
              '_view_observer_callback', '_view_observer_active', '_view_observer_setup',
              '_set_grid_button_state'))
    header = (start.split('if FreeCAD.GuiUp:')[0] +
        'def _drnas_ensure_view_observer():\n'
        '    """Install the original GUI hooks once, only when FreeCAD GUI is ready."""\n'
        '    global ' + ', '.join(names) + '\n'
        f'    if callable(globals().get("{required}")):\n'
        '        return\n'
        '    if not FreeCAD.GuiUp:\n'
        '        raise RuntimeError("FreeCAD GUI is required for Draft view observers")\n')
    text = (prefix + header + block.rstrip() +
            '\n\nif FreeCAD.GuiUp:\n    _drnas_ensure_view_observer()\n' + suffix)
    _write_checked(path, text)


def ensure_view_observers_on_activation(path):
    """Call lazy definitions only for modules that lacked their original GUI hooks."""
    text = path.read_text(encoding='utf-8')
    old = '        if hasattr(WorkingPlane, "_view_observer_start"):\n'
    new = ('        if not hasattr(WorkingPlane, "_view_observer_start"):\n'
           '            WorkingPlane._drnas_ensure_view_observer()\n'
           '        if not hasattr(grid_observer, "_view_observer_setup"):\n'
           '            grid_observer._drnas_ensure_view_observer()\n' + old)
    text = _replace_once(text, old, new, 'Draft/BIM activation view observer')
    _write_checked(path, text)


def instrument_bim_initgui(path):
    """Keep the original Python exception before Qt displays a generic error."""
    text = path.read_text(encoding='utf-8')
    helper = '''
def _drnas_trace_bim(method):
    from functools import wraps

    @wraps(method)
    def traced(self):
        try:
            return method(self)
        except Exception:
            try:
                import traceback
                from drnas_android_runtime import _drnas_mark
                _drnas_mark("BIM " + method.__name__ + " failed\\n" + traceback.format_exc())
            except Exception:
                # A logging failure must never replace the workbench error.
                pass
            raise

    return traced


'''
    marker = 'class BIMWorkbench(Workbench):'
    text = _replace_once(text, marker, helper + marker, 'BIM workbench class')
    for method in ('Initialize', 'Activated', 'Deactivated'):
        signature = f'    def {method}(self):'
        text = _replace_once(text, signature, '    @_drnas_trace_bim\n' + signature,
                             'BIM ' + method)
    _write_checked(path, text)


def adapt_android_bim_draft(destination):
    root = destination / 'Mod'
    instrument_bim_initgui(root / 'BIM/InitGui.py')
    adapt_optional_draft_techdraw(root / 'Draft/draftguitools/gui_shape2dview.py')
    defer_optional_ifc_updater_dependencies(root / 'BIM/nativeifc/ifc_openshell.py')
    make_view_observer_gui_ready(root / 'Draft/WorkingPlane.py', working_plane=True)
    make_view_observer_gui_ready(root / 'Draft/draftutils/grid_observer.py', working_plane=False)
    for workbench in ('Draft', 'BIM'):
        ensure_view_observers_on_activation(root / workbench / 'InitGui.py')
    print('PASS: Android BIM/Draft optional dependency and late GUI observer paths adapted')


def generate_arch_sql(source, target):
    """Mirror the upstream CMake ArchSqlParser target without shipping Lark."""
    resources = source / 'src/Mod/BIM/Resources'
    output = target / 'generated_sql_parser.py'
    subprocess.run([sys.executable, str(resources / 'ArchSqlParserGenerator.py'),
                    str(resources / 'ArchSql.lark'), str(output)], check=True)
    # Simulate the APK's lack of host site-packages and check the API ArchSql imports.
    subprocess.run([sys.executable, '-I', '-S', '-B', '-c', """
import sys
sys.path.insert(0, sys.argv[1])
from generated_sql_parser import (Lark_StandAlone, UnexpectedCharacters,
                                  UnexpectedEOF, UnexpectedToken, VisitError)
Lark_StandAlone().parse("SELECT Name FROM document")
""", str(target)], check=True)


def stage(source, destination, rcc):
    count = 0
    for module, resource in (('BIM', 'Arch'), ('Draft', 'Draft'), ('Help', 'Help'), ('Tux', 'Tux')):
        original = source / 'src/Mod' / module
        target = destination / 'Mod' / module
        count += copy_scripts(original, target)
        if module in ('Draft', 'BIM'):
            count += copy_scripts(original / 'Resources',
                                  destination / 'share/Mod' / module / 'Resources')
        compile_resources(rcc, target, resource)
    generate_arch_sql(source, destination / "Mod/BIM")
    adapt_android_bim_draft(destination)
    count += copy_scripts(source / 'src/Mod/Show', destination / 'Mod/Show')
    count += copy_scripts(source / 'src/3rdParty/lazy_loader',
                          destination / 'lib/lazy_loader')
    count += copy_scripts(Path(__file__).with_name('python-compat'), destination / 'Mod')
    missing = [name for name in REQUIRED if not (destination / name).is_file()]
    if missing:
        raise SystemExit(f'Incomplete BIM/Draft restore resources: {missing}')
    print(f'PASS: staged {count} pinned FreeCAD module assets and compiled four Qt resource bundles')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit('Usage: stage-bim-resources.py pinned-FreeCAD-source resource-dir host-rcc')
    stage(*map(Path, sys.argv[1:]))
