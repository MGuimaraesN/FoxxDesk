import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from apply_foxxdesk_rebrand import RebrandError, apply_patch, diff_patch, overlay_errors
from foxxdesk_identity import ROOT, apply_identity, identity_rules, read_profile

ENTRY = {"file": "build.patch", "source": "build.yml", "output": "foxxdesk-build.yml", "status": "apply"}


def commit(root: Path, files: dict[str, str]) -> str:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    git = ["git", "-C", str(root), "-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "vendor"], check=True)
    return subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


class Rebrand(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def test_a_patch_that_no_longer_applies_stops_and_keeps_the_output(self):
        vendor = commit(self.root, {"build.yml": "a\nb\nc\n"})
        (self.root / "patches").mkdir()
        (self.root / "patches/build.patch").write_bytes(diff_patch(b"a\nb\nc\n", b"a\nB\nc\n", "build.yml"))
        self.assertTrue(apply_patch(self.root, vendor, ENTRY))
        self.assertFalse(apply_patch(self.root, vendor, ENTRY))
        self.assertEqual((self.root / "foxxdesk-build.yml").read_text(), "a\nB\nc\n")

        vendor = commit(self.root, {"build.yml": "a\nX\nc\n"})
        with self.assertRaisesRegex(RebrandError, "patches/build.patch does not apply to build.yml(.|\n)*merge-file"):
            apply_patch(self.root, vendor, ENTRY)
        self.assertEqual((self.root / "foxxdesk-build.yml").read_text(), "a\nB\nc\n")

    def test_an_overlay_path_added_upstream_is_reported(self):
        vendor = commit(self.root, {"SECURITY.md": "upstream\n", "src/main.rs": "\n"})
        (self.root / "overlay").mkdir()
        (self.root / "overlay/MANIFEST").write_text("# FoxxDesk-only\nSECURITY.md\noverlay/\n")
        errors = overlay_errors(self.root, vendor)
        self.assertEqual(len(errors), 1)
        self.assertRegex(errors[0], "^SECURITY.md: exists in vendor/rustdesk")

    def test_identity_follows_the_profile_and_a_second_run_changes_nothing(self):
        identity, _ = read_profile()
        identity = dict(identity, version="9.8.7", android_build=99)
        for path in identity_rules(identity):
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, self.root / path)
        self.assertIn("Cargo.toml", apply_identity(self.root, identity))
        self.assertEqual(apply_identity(self.root, identity), [])
        self.assertIn('name = "foxxdesk"\nversion = "9.8.7"', (self.root / "Cargo.toml").read_text())
        self.assertIn('name = "foxxdesk"\nversion = "9.8.7"', (self.root / "Cargo.lock").read_text())
        self.assertIn("version: 9.8.7+99", (self.root / "flutter/pubspec.yaml").read_text())


if __name__ == "__main__":
    unittest.main()
