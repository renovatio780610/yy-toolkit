# -*- mode: python ; coding: utf-8 -*-
import json
import os

_icon = os.path.join(SPECPATH, 'assets', 'app.ico')
_brand_path = os.path.join(SPECPATH, 'branding', 'default.json')
with open(_brand_path, encoding='utf-8-sig') as _f:
    _exe_name = json.load(_f).get('exe_name', 'YY-Toolkit')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('locales', 'locales'),
        ('assets', 'assets'),
        ('web', 'web'),
        ('branding', 'branding'),
    ],
    hiddenimports=[
        'backend.marketing',
        'webview',
        'webview.platforms.winforms',
        'webview.platforms.edgechromium',
        'clr',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=_exe_name,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
    icon=_icon,
)
