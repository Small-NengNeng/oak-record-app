# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec：打包 main.py 为 Windows 可执行文件
# 在 record 目录下执行: pyinstaller main/main.spec
# 使用「目录模式」(onedir)，避免 depthai 在单文件 exe 下无法发现设备

import os
from PyInstaller.utils.hooks import collect_all, collect_submodules

# spec 位于 main/main.spec，故 SPECPATH = main 目录
main_dir = SPECPATH

# depthai 是 .pyd 扩展，collect_all 会跳过；需手动收集同目录下 DLL（设备发现依赖）
depthai_datas = []
depthai_binaries = []
depthai_hiddenimports = []
try:
    import depthai as _dai
    _sp = os.path.dirname(_dai.__file__)
    for _name in os.listdir(_sp):
        if _name.endswith('.dll') and (
            'depthai' in _name.lower() or 'libusb' in _name.lower()
            or 'avcodec' in _name or 'avformat' in _name or 'avutil' in _name
            or 'concrt' in _name or 'dynamic_calibration' in _name
            or 'msvcp140' in _name
        ):
            _path = os.path.join(_sp, _name)
            if os.path.isfile(_path):
                depthai_binaries.append((_path, '.'))
except Exception:
    pass

a = Analysis(
    [os.path.join(main_dir, 'main.py')],
    pathex=[main_dir],
    binaries=depthai_binaries,
    datas=depthai_datas,
    hiddenimports=[
        'cv2', 'numpy', 'depthai',
        'PyQt5.QtCore', 'PyQt5.QtGui', 'PyQt5.QtWidgets',
        'core', 'core.config', 'core.save_utils', 'core.pipeline_capture',
    ] + depthai_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

# 目录模式（onedir）：exe 与所有 dll 同目录，depthai 才能正常发现设备
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='oak_rgb_depth_capture',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='oak_rgb_depth_capture',
)
