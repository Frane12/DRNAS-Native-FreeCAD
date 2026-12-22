#!/usr/bin/env python3
"""Native context-specific GL_MULTISAMPLE guard, also safe with GLES-only headers."""
# SPDX-License-Identifier: LGPL-2.1-or-later
OLD = """    QOpenGLFunctions* functions = w->context() ? w->context()->functions() : nullptr;
    const bool multisampleEnabled = functions && functions->glIsEnabled(GL_MULTISAMPLE) == GL_TRUE;"""
NEW = """#if defined(GL_MULTISAMPLE)
    QOpenGLContext* multisampleContext = w->context();
    QOpenGLFunctions* functions = multisampleContext && !multisampleContext->isOpenGLES()
        ? multisampleContext->functions() : nullptr;
    const bool multisampleEnabled = functions && functions->glIsEnabled(GL_MULTISAMPLE) == GL_TRUE;
#endif"""
RESTORE = """    if (functions) {
        if (multisampleEnabled) {
            functions->glEnable(GL_MULTISAMPLE);
        }
        else {
            functions->glDisable(GL_MULTISAMPLE);
        }
    }"""

def patch_native_multisample(source):
    if source.count(OLD) != 1 or source.count(RESTORE) != 1:
        raise RuntimeError("Pinned Quarter multisample state or restore changed")
    return source.replace(OLD, NEW, 1).replace(
        RESTORE, "#if defined(GL_MULTISAMPLE)\n" + RESTORE + "\n#endif", 1)

