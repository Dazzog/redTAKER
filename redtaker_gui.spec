# -*- mode: python ; coding: utf-8 -*-

import pathlib
import sys, os

from PyInstaller.utils.hooks import (
    collect_submodules, collect_data_files, collect_dynamic_libs
)
from PyInstaller.utils.win32.versioninfo import (
    VSVersionInfo, FixedFileInfo, StringFileInfo, StringTable,
    StringStruct, VarFileInfo, VarStruct
)

try:
    base_path = pathlib.Path(__file__).parent.resolve()
except NameError:
    base_path = pathlib.Path(os.getcwd()).resolve()

block_cipher = None

# Ressourcen (Icons, Fonts)
datas = [
    (str(base_path / "assets" / "MaterialSymbolsOutlined.ttf"), "assets"),
    (str(base_path / "assets" / "icon.ico"), "assets"),
]

a = Analysis(
    ['redtaker_gui.py'],
    pathex=[str(base_path)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtWidgets',
        'qdarktheme',
        # Weitere hidden imports falls nötig
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=['pytest','numpy.f2py.tests','torch','PyQt5', 'PyQt6', 'PySide2', 'PySide'],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='redtaker_gui',
    debug=False,
    strip=False,
    upx=True,
    console=False,
    icon=str(base_path / "assets" / "icon.ico"),
)
