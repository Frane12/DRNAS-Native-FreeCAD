#!/usr/bin/env python3
"""Context-specific GL_MULTISAMPLE guard, independent of platform and GL4ES."""
# SPDX-License-Identifier: LGPL-2.1-or-later
OLD = "    QOpenGLFunctions* functions = w->context() ? w->context()->functions() : nullptr;"
NEW = "    QOpenGLContext* multisampleContext = w->context();\n    QOpenGLFunctions* functions = multisampleContext && !multisampleContext->isOpenGLES()\n        ? multisampleContext->functions() : nullptr;"

def patch_native_multisample(source):
    if source.count(OLD) != 1:
        raise RuntimeError("Pinned Quarter multisample state changed")
    return source.replace(OLD, NEW, 1)
