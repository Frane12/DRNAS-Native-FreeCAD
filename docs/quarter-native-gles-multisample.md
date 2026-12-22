# Quarter native OpenGL ES multisampling compatibility

Scope: FreeCAD d4ffc7f725973e073907746e88d320d3e438fd34, src/Gui/Quarter/QuarterWidget.cpp. The actual QuarterWidget paintEvent makes the QOpenGLWidget context current, performs Coin redraw, queries native Qt QOpenGLFunctions, paints the inherited QGraphicsView, then restores the context and multisample state. The old desktop GL_MULTISAMPLE state query/enable/disable is invalid on OpenGL ES; native multisampling is defined by framebuffer sample configuration.

The existing Android build patch already compiled out the code behind ANDROID. Replace that build-time platform check with runtime QOpenGLContext::isOpenGLES(). A non-Android GLES context is now also guarded. Qt's native query path is distinct from Coin3D desktop OpenGL translated through GL4ES. This is not a request to change AA sample configuration, EGL context ownership or the FreeCAD render algorithm. Desktop state restoration, Qt painting and actual redraw remain unchanged. No shader/driver workarounds.

Validation: 2 compiled host regression tests (GLES no invalid calls; desktop restore enabled/disabled; no context; all paint calls preserved; source anchor fail-closed). Exact native patch matched pinned upstream source once. Android hardware remains to be validated. Earlier PR #16's phone log showed unrelated GLES-invalid Coin calls to stipple, polygon offset line/point, RGBA query and line-width-range. Those are a separate issue because GL4ES may intentionally translate desktop features; compile-time suppression changes rendering fidelity. Keep separate and validate symbol provenance plus transparency, line/point offsets and wireframe modes before proposing a Coin fix.

Adreno 840/830/810 device matrix (run same signed test APK, no hardware claim without logs):
- Retain current sample count baseline; verify actual context API/version, GPU vendor/renderer, viewport FBO size and samples.
- Native Coin New, create constrained Sketcher rectangle, Pad, Pocket, select face/edge/vertex, rotate/pan/zoom, rotate screen/reparent/resume, save and reopen FCStd.
- Record app version/build SHA, model, Android version, GPU driver, GL_INVALID_ENUM callback counts by callsite, frame p50/p95/p99 and thermal/battery snapshots at equal scene/resolution and display refresh.
- Compare default sample setting to optional 2x/4x only if framebuffer reports supported sample count; fall back cleanly if incomplete. No device ID based driver disabling, no forced Vulkan/Turnip, no claims about performance without measured values.

Upstream patch is separate and contains only QuarterWidget.cpp context capability guard. Original FreeCAD code license stays unchanged; local helper/test derive existing PR #16. Maintainer communication and submission require owner review; no external communication performed.
