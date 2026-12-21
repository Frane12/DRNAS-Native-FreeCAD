## Current FreeCAD Android working baseline

**APK 326 is confirmed on the user's Android phone for Open, real FCStd
rendering, Save and reopening the saved document.** Development continues on
`feature/full-freecad-android`; the exact tested snapshot is
`baseline/android-working-326`. The earlier Open baseline 316 is also retained.
See [WORKING_BASELINE.md](WORKING_BASELINE.md) for source/binary provenance,
[APK download](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions/runs/40330149643/artifacts/12654457741),
device evidence and the scope of validation.

## ✅ Native CAD Viewer + STL LAB v0.0.4 — Android arm64-v8a

[**Successful CI run #39565267562**](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions/runs/39565267562) • [**Download Android APK artifact ZIP**](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions/runs/39565267562/artifacts/12329646322)

**New:** shape chooser (Boolean-drilled box, solid cube, cylinder, sphere), automatic camera fit, shaded OCCT tessellation, optional **triangle edges**, Android SAF **Save STL** (binary STL mesh, dimensions in mm, no external storage permission). Previously phone-tested native CAD and upstream FreeCAD C++ tests remain available. The blue CAD compass launcher icon is retained.

CI **PASS**: original Android OCCT + FreeCAD Base C++ cross-compile, native JNI, Java STL binary-format unit test, Gradle APK build, signing (v2), arm64-v8a package check. The original OCCT 19-library Android SDK was restored from verified cache; **no OCCT rebuild**. FreeCAD C++ ccache was restored but reported zero compiler hits in this run — treat further optimization as pending. **New shape-switching and STL saving have not yet been tested on a physical phone.**

This is **still a prototype native CAD viewer**, not the full FreeCAD application or parametric `.FCStd` editing environment. [CAD viewer details](docs/cad-viewer-stl.md)

## ✅ Android 3D Render LAB v0.0.3 (build success — hardware test pending)

[GitHub Actions run #39563209652](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions/runs/39563209652) successfully cross-compiled, linked, signed and packaged **DRNAS FreeCAD Render LAB** for arm64-v8a with the new blue mechanical CAD icon.

📱 **[Download Render LAB debug APK artifact ZIP](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions/runs/39563209652/artifacts/12328542985)** — extract the APK from the ZIP. Android package ID is `org.drnas.freecad.coreprobe`; if an older Core LAB debug build is installed, uninstall that old APK first because CI debug signing certificates can differ.

The renderer displays **real OCCT Boolean B-Rep triangulation** (10×20×30 box with cylindrical through-hole) via JNI and Android OpenGL ES 2.0, not a placeholder GL cube. Rotate with one finger, pinch to zoom, pan with two fingers, or reset camera. Previously validated Android native CAD geometry and upstream FreeCAD Base C++ tests are preserved. The output newline display bug is fixed.

**Status: GitHub CI passes** and verifies Android ELF architecture, JNI shared libraries and APK v2 signature. We still need a **physical-device render test** to confirm visible triangles and touch controls. This is a 3D CAD geometry viewer/prototype, *not the complete FreeCAD GUI, FreeCADBase or FreeCADApp*.

OCCT kernel was restored from the existing verified cache (19 libs), not rebuilt. The separate FreeCAD source CCache and Gradle caches remain enabled. See [implementation and limitations](docs/native-render-lab.md).

## Independent FreeCAD C++ Android Core LAB (development branch)

On branch `feature/freecad-base-android`, a real subset of **upstream FreeCAD's own Base64.cpp and Vector3D.cpp** now cross-compiles with Android NDK, alongside the already phone-tested OpenCASCADE kernel. The FreeCAD host C++ tests passed and the Android shared library/PIE ELF audits passed. The **separate Android Core LAB debug APK is successfully built, signed and packed**: [Run #39560534869](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions/runs/39560534869), [APK artifact ZIP](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions/runs/39560534869/artifacts/12327696324).

App ID `org.drnas.freecad.coreprobe` is deliberately different from the OCCT smoke app; they can coexist. Test **RUN REAL FREECAD C++ TEST** on a phone and capture PASS/FAIL. Native Android execution of the FreeCAD source has **not yet** been verified on a device (unlike the previously confirmed OCCT operations).

**Not a full FreeCADBase or FreeCADApp build.** Compiling 2 upstream C++ files is an initial source-port validation, not a parametric FreeCAD document/Part runtime. The real FreeCADBase/App dependencies (Qt6, ICU, Python/PyCXX, Xerces-C, Boost, etc.) remain. The saved verified OCCT native cache is reused; no expensive OCCT rebuild.

# DRNAS Native FreeCAD — Android ARM64

**A native Android ARM64 port of FreeCAD, developed by Frane Drnas ([Frane12](https://github.com/Frane12)).**

The project brings FreeCAD to Android phones and tablets as an application running directly on the device. It uses Android ARM64 builds of FreeCAD and its dependencies, without CPU emulation or a remote desktop.

This is an independent community port built on the work of the [FreeCAD](https://www.freecad.org/) community and [Open CASCADE Technology](https://github.com/Open-Cascade-SAS/OCCT). It is currently under active development and is not an official FreeCAD release.

## Current status

As of **24 October 2026**, development has progressed beyond the early geometry-only tests documented below. The developer has reported successful on-device 3D rendering and model interaction on an Android ARM64 phone.

Current development focuses on:

- Integrating and stabilizing the FreeCAD workspace and rendering on Android.
- Improving touch input, camera interaction, zoom, and selection.
- Adapting dialogs, toolbars, and layouts to portrait and landscape screens.
- Packaging the required native libraries and Python dependencies reliably.
- Improving startup, diagnostics, and crash handling.

Working rendering and interaction are development milestones, not a claim that every FreeCAD workbench, file format, or desktop feature is supported. Compatibility across Android devices and graphics drivers still needs broader testing.

## Development and testing

The primary native GUI integration branch is [`feature/full-freecad-android`](https://github.com/Frane12/DRNAS-Native-FreeCAD/tree/feature/full-freecad-android). Other branches contain experiments and earlier milestones.

Build and packaging activity is available in [GitHub Actions](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions). A successful compilation or APK packaging run does not by itself establish that a feature works on a physical device. Experimental artifacts may target different rendering or integration tests.

Public testing is planned. Installation instructions and a clearly identified test build will be documented here when ready.

## Roadmap

1. Stabilize rendering, document interaction, and application startup on physical devices.
2. Refine touch controls and responsive layouts for phones and tablets.
3. Validate workbenches, Python dependencies, and file operations individually.
4. Publish reproducible build instructions and organized public testing guidance.
5. Explore contributing suitable Android compatibility changes upstream and maintaining compatibility with future FreeCAD releases.

These are development goals; no release dates or upstream support commitments are implied.

## Collaboration with the FreeCAD community

Technical feedback from FreeCAD maintainers, Android developers, and testers is welcome. Areas of particular interest include graphics integration, Qt on Android, native dependency builds, and maintainable platform compatibility changes.

The long-term aim is to keep the port aligned with FreeCAD's official release cycle. Potential collaboration could include reviewing focused compatibility patches, sharing technical guidance, and discussing how Android updates could follow future FreeCAD releases. This remains a proposal for discussion, rather than an existing agreement with the FreeCAD project.

For questions or collaboration, [open an issue](https://github.com/Frane12/DRNAS-Native-FreeCAD/issues) or visit [Frane12 on GitHub](https://github.com/Frane12).

## Credits

FreeCAD and its dependencies are the work of their respective authors and communities. Original licenses and copyright notices remain applicable. The FreeCAD name is used to identify the upstream project; this port does not imply endorsement by FreeCAD or the FreeCAD Project Association.

---

## Early build milestones and developer tests

The following notes preserve the initial geometry SDK and smoke-test history. Their “not yet FreeCAD” and “not yet verified” statements describe those individual early artifacts, not the current port as a whole.

### Verified phase 1: OCCT 7.9.3 Android geometry SDK
[Successful GitHub Actions run #39553822111 (attempt 3)](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions/runs/39553822111) cross-compiled **19 AArch64 Android ELF shared libraries**, plus SDK headers. Android NDK PIE check passed, ELF ABI audit passed, SHA-256 manifest produced. The result is an **OCCT CAD kernel**, **not yet a compiled FreeCAD application or GUI**.

Build details: Linux x86_64 cross-compiles via Android NDK 27.2, Android API 26, arm64-v8a, Bionic and /system/bin/linker64. 2 GB **ccache** and a separate **verified installed-OCCT cache** are enabled; both were saved successfully.

### Phase 2: Android CAD geometry smoke harness
[Android geometry smoke workflow](.github/workflows/geometry-android-arm64.yml) restores the already verified OCCT SDK from **cache only**, then cross-links a tiny standalone Android bridge (`libdrnas_occt_geometry.so`) and CLI (`drnas-geometry-check`). It models a 10×20×30 box, subtracts a cylindrical through-hole, validates B-Rep, checks analytic volume, and triangulates the result. Its CI verifies compilation and ELF dependencies only; **the geometry operations themselves require execution on an Android device**. Phase 2 is not FreeCAD Core and not an APK.

After a successful phase-2 build, download the artifact, extract it and send the `geometry-arm64` directory to an Android phone with adb:
```sh
adb push geometry-arm64 /data/local/tmp/drnas-freecad
adb shell chmod 755 /data/local/tmp/drnas-freecad/drnas-geometry-check
adb shell 'LD_LIBRARY_PATH=/data/local/tmp/drnas-freecad/lib /data/local/tmp/drnas-freecad/drnas-geometry-check'
```
Expected success output: `DRNAS OCCT ARM64 geometry PASS, box-minus-bore volume=... mm3`.
This is a developer smoke test, not an end-user Android installation.

### Phase 3: isolated Android CAD core smoke APK
[**Successful native Android APK build #39557289867**](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions/runs/39557289867) — includes a **debug-signed APK** with a minimal Android UI, JNI bridge and all Open CASCADE Android ARM64 libraries. [Download build artifact ZIP](https://github.com/Frane12/DRNAS-Native-FreeCAD/actions/runs/39557289867/artifacts/12325649914), unzip and install the `DRNAS-FreeCAD-CAD-Smoke-arm64-debug.apk` on an ARM64 Android phone.

The native test automatically models a box and subtracts a cylindrical hole; the screen reports PASS / FAIL, volume and meshing status. **On-device execution is not yet verified** — CI verifies compilation, packaging, ELF architecture and APK signature only. This is **not yet the FreeCAD application**.

The APK workflow restores the previously verified OCCT SDK cache (no kernel recompilation). Its smaller JNI compiler cache and Gradle dependency cache are also enabled.

Android ARM64 uses Bionic and the Android linker rather than desktop Linux glibc.
