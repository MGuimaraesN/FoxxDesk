#!/usr/bin/env python3
"""Validate the Android package migration before costly native compilation."""
import argparse
from pathlib import Path
import re
import subprocess

KOTLIN = Path('flutter/android/app/src/main/kotlin')
PACKAGE = KOTLIN / 'com/foxxdesk'
OLD_PACKAGE = KOTLIN / 'com/carriez/flutter_hbb'
CLASSES = ('AudioRecordHandle', 'BootReceiver', 'DocumentDescriptors', 'DocumentLogs',
    'DocumentPicker', 'DocumentStorage', 'DocumentTree', 'FloatingWindowService',
    'InputService', 'KeyboardKeyEventMapper', 'MainActivity', 'MainApplication',
    'MainService', 'PermissionRequestTransparentActivity', 'RdClipboardManager',
    'VolumeController', 'common')


def validate_source(rel, text):
    if rel == KOTLIN / 'ffi.kt':
        if not re.search(r'(?m)^package ffi\s*$', text) or not re.search(r'(?m)^import com\.foxxdesk\.RdClipboardManager\s*$', text):
            raise ValueError('ffi.kt: expected package ffi and import com.foxxdesk.RdClipboardManager')
        if not re.search(r'\bobject FFI\b', text):
            raise ValueError('ffi.kt: missing FFI object')
    else:
        package = 'hbb' if rel.stem == 'KeyboardKeyEventMapper' else 'com.foxxdesk'
        if not re.search(r'(?m)^package '+re.escape(package)+r';?\s*$', text):
            raise ValueError(f'{rel}: unexpected Kotlin package (expected {package})')
        if rel.stem == 'RdClipboardManager' and not re.search(r'\bclass RdClipboardManager\b', text):
            raise ValueError(f'{rel}: missing clipboard class')


def expected_paths():
    return [KOTLIN/'ffi.kt', *(PACKAGE/(name+'.kt') for name in CLASSES)]


def check(root, require_tracked=False):
    if (root/OLD_PACKAGE).exists(): raise ValueError('Legacy Android Kotlin directory still exists')
    for rel in expected_paths():
        p=root/rel
        if not p.is_file(): raise ValueError(f'Missing Android source: {rel}')
        validate_source(rel,p.read_text(encoding='utf-8'))
        if require_tracked:
            result=subprocess.run(['git','ls-files','--error-unmatch','--',rel.as_posix()],cwd=root,capture_output=True)
            if result.returncode: raise ValueError(f'Android source not tracked by Git: {rel}; add it before publishing')
    print('Android sources OK: 17 classes and ffi.FFI')


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--target',default='.')
    ap.add_argument('--require-tracked',action='store_true')
    args=ap.parse_args()
    try: check(Path(args.target).resolve(),args.require_tracked)
    except (ValueError,OSError) as e: raise SystemExit(str(e))
