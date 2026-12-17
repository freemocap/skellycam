# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all, collect_dynamic_libs, collect_submodules, collect_delvewheel_libs_directory
import cv2
import os

datas = []
binaries = []
hiddenimports = ["encodings.idna", "skellycam.certify_values"]  # the certify copy imports it by name

# ── OpenCV ──
# Only collect what we need from cv2 instead of collect_all which grabs
# test data, haarcascades, DNN models, and other bloat.
binaries.extend(collect_dynamic_libs('cv2'))
hiddenimports.extend(collect_submodules('cv2'))
datas, binaries = collect_delvewheel_libs_directory(
    'cv2_enumerate_cameras', datas=datas, binaries=binaries,
)

# ── setuptools (needed by some vendored deps at runtime) ──
setuptools_datas, _, setuptools_hidden = collect_all('setuptools')
datas.extend(setuptools_datas)
hiddenimports.extend(setuptools_hidden)

# Ensure jaraco.text lorem ipsum file is included
jaraco_text_path = os.path.join(
    os.path.dirname(__import__('setuptools', fromlist=['_vendor']).__file__),
    '_vendor', 'jaraco', 'text'
)
if os.path.isdir(jaraco_text_path):
    datas.append((os.path.join(jaraco_text_path, '*.txt'), 'setuptools/_vendor/jaraco/text/'))

# ── The build file of the certify report (specs/certify.md 3.5.2, P7): the installer build of CI writes it ──
build_file = os.path.join('skellycam', 'build_info.json')
if os.path.isfile(build_file):
    datas.append((build_file, 'skellycam'))

# ── The certify relay address (specs/certify.md 22.7): only when the build wrote it; with no file, reporting is off ──
relay_file = os.path.join('skellycam', 'certify_relay_url.txt')
if os.path.isfile(relay_file):
    datas.append((relay_file, 'skellycam'))

# ── The list of the reason codes and their texts for a host (specs/certify.md 3.8 item 2) ──
datas.append((os.path.join('skellycam', 'REASON_CODES.md'), 'skellycam'))

# ── The list of known cameras of the camera names (specs/certify.md 9.4) ──
datas.append((os.path.join('skellycam', 'core', 'camera', 'known_cameras.json'), os.path.join('skellycam', 'core', 'camera')))

a = Analysis(
    ['skellycam/__main__.py'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # ── Test frameworks ──
        'pytest',
        'pytest_asyncio',
        '_pytest',

        # ── Dev/build tools ──
        'nuitka',
        'ruff',
        'bumpver',
        'pip_tools',
        'poethepoet',
        'pyinstaller',
        'setuptools',

        # ── scipy is only used in tests ──
        'scipy',

        # ── Heavy unused stdlib/third-party modules ──
        'tkinter',
        '_tkinter',
        'matplotlib',
        'IPython',
        'notebook',
        'sphinx',
        'docutils',

        # ── Debug/profile tools ──
        'pdb',
        'cProfile',
        'profile',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='skellycam_server',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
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
    upx=False,
    name='skellycam_server',
)
