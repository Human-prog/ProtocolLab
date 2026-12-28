# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.building.build_main import Analysis, PYZ, EXE
from PyInstaller.building.datastruct import Tree

import os

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

BASE_DIR = r"C:\Users\Arega\Desktop\Projects\High Priority\ProtocolLab\backend"
APP_DIR = os.path.join(BASE_DIR, "app")
# Package the current React/Vite build, not the legacy bundle that may remain
# under backend/app/dist from an earlier desktop build.
FRONTEND_DIST = os.path.normpath(os.path.join(BASE_DIR, "..", "frontend", "dist"))

# ---------------------------------------------------------------------------
# Hidden imports
# ---------------------------------------------------------------------------

hiddenimports = [
    "fastapi",
    "fastapi.routing",
    "fastapi.exception_handlers",
    "fastapi.datastructures",
    "fastapi.middleware",
    "fastapi.middleware.cors",
    "fastapi.responses",
    "fastapi.openapi",
    "fastapi.openapi.utils",
    "fastapi.openapi.docs",
    "fastapi.encoders",
    "fastapi.params",
    "fastapi.requests",
    "fastapi.staticfiles",
    "fastapi.templating",
    "uvicorn",
    "uvicorn.config",
    "uvicorn.server",
    "uvicorn.lifespan",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.protocols.websockets.wsproto_impl",
    "pydantic",
    "pydantic.fields",
    "pydantic.main",
    "pydantic.networks",
    "pydantic.types",
    "pydantic_core",
    "pydantic_core._pydantic_core",
    "starlette",
    "starlette.applications",
    "starlette.middleware",
    "starlette.middleware.cors",
    "starlette.middleware.gzip",
    "starlette.responses",
    "starlette.routing",
    "starlette.staticfiles",
    "starlette.templating",
    "anyio",
    "anyio.abc",
    "anyio._backends",
    "anyio._backends._asyncio",
    "anyio._backends._trio",
    "anyio._core",
    "anyio._core.anyio",
    "anyio._core.blocking",
    "anyio._core.eventloop",
    "anyio._core.futures",
    "anyio._core.locks",
    "anyio._core.memory",
    "anyio._core.resources",
    "anyio._core.synchronization",
    "anyio._core.subprocess",
    "anyio._core.tasks",
    "h11",
    "h11._events",
    "h11._connection",
    "h11._util",
    "h11._writers",
    "h11._readers",
    "h11._headers",
    "h11._abnf",
    "httpcore",
    "httpcore._backends",
    "httpcore._backends.asyncio",
    "httpcore._backends.sync",
    "httpcore._exceptions",
    "httpcore._models",
    "httpcore._transports",
    "httpcore._transports.asyncio",
    "httpcore._transports.sync",
    "httpcore._transports.wsgi",
    "idna",
    "certifi",
    "anyio",
    "click",
    "colorama",
    "iniconfig",
    "packaging",
    "pluggy",
    "typing_extensions",
    "annotated_types",
    "email",
    "email.mime",
    "email.mime.text",
    "email.mime.multipart",
    "email.mime.application",
    "email.mime.image",
    "email.mime.audio",
    "email.mime.base",
    "email.mime.nonmultipart",
    "email.header",
    "email.charset",
    "email.encoders",
    "email.utils",
    "email.parser",
    "email.feedparser",
    "email.errors",
    "webview",
    "webview.window",
    "webview.screen",
    "webview.menu",
    "webview.file_dialog",
    "webview.css",
    "webview.js",
    "webview.platforms",
    "webview.platforms.windows",
    "webview.platforms.linux",
    "webview.platforms.darwin",
]

# ---------------------------------------------------------------------------
# Data files (frontend static assets)
# ---------------------------------------------------------------------------

datas = [
    (FRONTEND_DIST, "app/dist"),
]

binaries = []

a = Analysis(
    ["desktop.py"],
    pathex=[BASE_DIR],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ()

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ProtocolLab",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
