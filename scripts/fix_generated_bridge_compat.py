#!/usr/bin/env python3
from pathlib import Path
import re
p = Path("flutter/lib/generated_bridge.dart")
s = p.read_text(encoding="utf-8")
if re.search(r"(?m)^\s*(?:class|typedef)\s+RustdeskImpl\b", s):
    print("RustdeskImpl: OK")
elif re.search(r"(?m)^\s*class\s+FoxxdeskImpl\b", s):
    p.write_text(s.rstrip() + "\n\ntypedef RustdeskImpl = FoxxdeskImpl;\n", encoding="utf-8")
    print("RustdeskImpl: alias added")
else:
    raise SystemExit("Unknown generated bridge API; refusing to guess an implementation")
