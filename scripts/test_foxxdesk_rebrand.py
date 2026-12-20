import base64
import os
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from apply_foxxdesk_rebrand import apply_changes, check_submodule, connection_config, connection_digest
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
        apply_changes(self.root, changes)
        self.assertEqual(identity_changes(self.root, self.identity), {})

    def test_failed_second_replacement_preserves_both_originals(self):
        changes = {"Cargo.toml": b"first", "Cargo.lock": b"second"}
        originals = {path: (self.root / path).read_bytes() for path in changes}
        replace = os.replace

        def fail_second(source, target):
            if target == self.root / "Cargo.lock":
                raise OSError("write failed")
            replace(source, target)

        with patch("os.replace", fail_second), self.assertRaises(OSError):
            apply_changes(self.root, changes)
        self.assertEqual({path: (self.root / path).read_bytes() for path in changes}, originals)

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
        self.assertEqual(connection_config(config, self.profile["connection"]), config)
        for field in ('"custom-rendezvous-server"', '"relay-server"', '"key"', "const RELAY_PORT:"):
            self.assertNotEqual(connection_digest(config.replace(field, "")), expected)

    def test_connection_changes_only_the_requested_defaults_and_round_trips(self):
        config = (ROOT / SUBMODULE / "src/config.rs").read_text().replace("\n", "\r\n")
        current = self.profile["connection"]
        custom = dict(id_server="id.example.org:21116", relay_server="relay.example.org",
                      api_server="https://api.example.org:8443", public_key=base64.b64encode(bytes(range(32))).decode())
        updated = connection_config(config, custom)
        for option, field in [("custom-rendezvous-server", "id_server"), ("relay-server", "relay_server"),
                              ("api-server", "api_server"), ("key", "public_key")]:
            self.assertIn(f'("{option}".to_owned(), "{custom[field]}".to_owned()),\r\n', updated)
        self.assertEqual(connection_config(updated, custom), updated)
        self.assertEqual(connection_config(updated, current), config)

    def test_rejects_credentials_and_invalid_connection_fields(self):
        config = (ROOT / SUBMODULE / "src/config.rs").read_text()
        for change in ({"api_server": "https://user:pass@example.org"}, {"api_server": "https://example.org?token=test"},
                       {"id_server": 'host"\\n'}, {"public_key": "-----BEGIN PRIVATE KEY-----"}, {"api_token": "test"}):
            with self.subTest(field=next(iter(change))), self.assertRaises(ValueError):
                connection_config(config, self.profile["connection"] | change)


if __name__ == "__main__":
    unittest.main()
