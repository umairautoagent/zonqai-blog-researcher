# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for building ZonqAI Blog Researcher Windows 10/11 executable."""

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

hiddenimports = (
    collect_submodules("src")
    + collect_submodules("keyring.backends")
    + [
        "openpyxl",
        "pandas",
        "lxml.etree",
        "lxml._elementpath",
        "bs4",
        "feedparser",
        "tldextract",
        "httpx",
        "pydantic",
        "sqlite3",
    ]
)

datas = (
    collect_data_files("tldextract")
    + [
        ("config.example.json", "."),
        ("assets/zonqai_icon.ico", "assets"),
        ("assets/zonqai_icon.png", "assets"),
    ]
)

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ZonqAI_Blog_Researcher",
    icon="assets/zonqai_icon.ico",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Native Windows GUI application (no background console window)
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ZonqAI_Blog_Researcher",
)
