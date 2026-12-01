# -*- mode: python ; coding: utf-8 -*-

import os

from PyInstaller.utils.hooks import collect_all


ONEDIR = os.environ.get("FLASHPIC_BUILD_MODE") == "onedir"


def keep_win64_tkdnd(entry):
    # tkinterdnd2 ships tkdnd for 12 platforms (~2.1MB); only win-x64 (Tcl 8.6) is used.
    blob = (entry[0] + "|" + (entry[1] if len(entry) > 1 else "")).replace("\\", "/")
    return "tkdnd/" not in blob or "tkdnd/win-x64/" in blob


customtkinter_datas, customtkinter_binaries, customtkinter_hiddenimports = collect_all("customtkinter")
dnd_datas, dnd_binaries, dnd_hiddenimports = collect_all("tkinterdnd2")

a = Analysis(
    ["upload_gui.py"],
    pathex=[],
    binaries=[b for b in customtkinter_binaries + dnd_binaries if keep_win64_tkdnd(b)],
    datas=[d for d in customtkinter_datas + dnd_datas if keep_win64_tkdnd(d)]
    + [
        ("flashpic/assets/logo.png", "flashpic/assets"),
        ("flashpic/assets/flashpic.ico", "flashpic/assets"),
        ("flashpic/assets/fonts/*.ttf", "flashpic/assets/fonts"),
        ("flashpic/assets/fonts/*OFL.txt", "flashpic/assets/fonts"),
        ("flashpic/assets/fonts/*LICENSE.txt", "flashpic/assets/fonts"),
    ],
    hiddenimports=customtkinter_hiddenimports
    + [m for m in dnd_hiddenimports if not m.startswith("tkinterdnd2.__pyinstaller")]
    + ["pystray._win32"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # requests' pyOpenSSL fallback is dead code (ssl.HAS_SNI is always true);
        # excluding it drops the whole cryptography/cffi/setuptools chain.
        "cryptography",
        "cffi",
        "_cffi_backend",
        "bcrypt",
        "urllib3.contrib.pyopenssl",
        # Optional urllib3 response codecs (gzip/deflate cover the upload APIs).
        "brotli",
        "brotlicffi",
        "zstandard",
        # Pillow AVIF and ICC support; the app only handles png/jpg/gif/webp/bmp/svg/ico.
        "PIL.AvifImagePlugin",
        "PIL._avif",
        "PIL.ImageCms",
        "PIL._imagingcms",
        # Pillow's optional array interface is unused; NumPy adds ~27MB (mostly OpenBLAS).
        "numpy",
        # Build-time helpers dragged in by tkinterdnd2.__pyinstaller and its graph.
        "PyInstaller",
        "setuptools",
        "pkg_resources",
        "jaraco",
        "platformdirs",
        "altgraph",
        "xml",
        "xmlrpc",
        "plistlib",
    ],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

# Tcl timezone data is only read by Tcl's clock command, which the app never uses.
a.datas = [d for d in a.datas if "_tcl_data/tzdata/" not in d[0].replace("\\", "/")]

exe_options = dict(
    name="FlashPic",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="flashpic/assets/flashpic.ico",
)

if ONEDIR:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        **exe_options,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=True,
        upx_exclude=[],
        name="FlashPic",
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        **exe_options,
    )
