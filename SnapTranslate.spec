# -*- mode: python ; coding: utf-8 -*-
# One-file build of SnapTranslate, trimmed of things the app never uses.
import os

EXCLUDES = [
    # Python modules SnapTranslate never imports
    "asyncio", "multiprocessing", "unittest", "pydoc", "doctest", "sqlite3",
    "lib2to3", "xmlrpc", "pdb", "test", "tkinter.test", "numpy",
    "pytesseract", "deep_translator",
    # Pillow codecs / modules not needed (AVIF alone is several MB)
    "PIL._avif", "PIL.AvifImagePlugin", "PIL._webp", "PIL.WebPImagePlugin",
    "PIL._imagingcms", "PIL.ImageCms", "PIL.ImageQt", "PIL.ImageShow",
]
# Tcl/Tk data not needed on Windows (native dialogs, no clock/time zones).
DROP = ("tzdata", os.path.join("_tk_data", "demos"), os.path.join("_tk_data", "images"),
        os.path.join("_tk_data", "msgs"), os.path.join("_tcl_data", "msgs"),
        os.path.join("_tcl_data", "http1.0"), os.path.join("_tcl_data", "opt0.4"))

a = Analysis(
    ["snaptranslate.py"],
    datas=[(os.path.join("engine", "tesseract"), "tesseract"),
           ("snaptranslate.ico", ".")],
    excludes=EXCLUDES,
    noarchive=False,
)
a.datas = [d for d in a.datas if not any(x in d[0] for x in DROP)]
a.binaries = [b for b in a.binaries
              if not any(x in b[0] for x in ("_avif", "_webp", "_imagingcms"))]
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="SnapTranslate",
    debug=False, strip=False, upx=False, console=False,
    icon="snaptranslate.ico", version="version_info.txt",
)
