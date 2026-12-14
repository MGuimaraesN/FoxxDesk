#!/usr/bin/env python3
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from foxxdesk_android_check import KOTLIN, check, expected_paths

ROOT = Path(__file__).resolve().parents[1]


class AndroidRegression(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        for relative in expected_paths():
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, path)
        shutil.copyfile(ROOT / ".gitignore", self.root / ".gitignore")

    def test_preflight_rejects_untracked_sources(self):
        check(self.root)
        with self.assertRaisesRegex(ValueError, "not tracked"):
            check(self.root, True)
        subprocess.run(["git", "-C", str(self.root), "add", "--", KOTLIN.as_posix()], check=True)
        check(self.root, True)

    def test_preflight_rejects_missing_source(self):
        (self.root / expected_paths()[1]).unlink()
        with self.assertRaisesRegex(ValueError, "Missing Android source"):
            check(self.root)

    def test_preflight_rejects_old_ffi_import(self):
        ffi = self.root / KOTLIN / "ffi.kt"
        text = ffi.read_text().replace(
            "import com.foxxdesk.RdClipboardManager",
            "import com.carriez.flutter_hbb.RdClipboardManager",
        )
        ffi.write_text(text)
        with self.assertRaisesRegex(ValueError, "expected package ffi and import"):
            check(self.root)


if __name__ == "__main__":
    unittest.main()
