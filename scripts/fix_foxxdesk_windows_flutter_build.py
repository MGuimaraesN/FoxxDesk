#!/usr/bin/env python3
# 1.5.4: only generated FFI alias, no legacy Dart source rewrites.
from pathlib import Path
import runpy
p = Path("flutter/lib/generated_bridge.dart")
if p.is_file():
    runpy.run_path("scripts/fix_generated_bridge_compat.py", run_name="__main__")
else:
    print("Generate bridge first via upstream workflow or build.py.")
