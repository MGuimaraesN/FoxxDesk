import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from apply_foxxdesk_rebrand import check_submodule, connection_digest
from foxxdesk_identity import ROOT, SUBMODULE, identity_changes, identity_rules, read_profile


class Rebrand(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.identity, self.profile = read_profile()
        for path in identity_rules(self.identity):
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, self.root / path)

    def test_preview_preserves_new_upstream_lines_and_second_run_is_empty(self):
        path = "flutter/linux/CMakeLists.txt"
        file = self.root / path
        expected = file.read_bytes() + b"\nset(NEW_UPSTREAM_FEATURE ON)\n"
        original = expected.replace(b'BINARY_NAME "foxxdesk"', b'BINARY_NAME "rustdesk"')
        file.write_bytes(original)
        changes = identity_changes(self.root, self.identity)
        self.assertEqual(file.read_bytes(), original)
        self.assertEqual(changes, {path: expected})
        file.write_bytes(changes[path])
        self.assertEqual(identity_changes(self.root, self.identity), {})

    def test_unknown_identifier_is_not_overwritten(self):
        path = self.root / "flutter/android/app/build.gradle"
        original = path.read_bytes().replace(b'namespace "com.foxxdesk"', b'namespace "other.app"')
        path.write_bytes(original)
        with self.assertRaisesRegex(ValueError, "build.gradle"):
            identity_changes(self.root, self.identity)
        self.assertEqual(path.read_bytes(), original)

    def test_server_defaults_and_ports_match_the_pinned_submodule(self):
        expected = self.profile["checks"]["connection_sha256"]
        check_submodule(ROOT, expected)
        config = (ROOT / SUBMODULE / "src/config.rs").read_text(encoding="utf-8")
        for field in ('"custom-rendezvous-server"', '"relay-server"', '"key"', "const RELAY_PORT:"):
            self.assertNotEqual(connection_digest(config.replace(field, "")), expected)


if __name__ == "__main__":
    unittest.main()
