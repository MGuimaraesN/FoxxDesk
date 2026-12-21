import base64
import os
import re
import shutil
import tomllib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from apply_foxxdesk_rebrand import Plan, apply_changes, check_submodule, connection_config, connection_digest
from foxxdesk_cleanup import RENAMES, merge_lines, migrated_sources
from foxxdesk_identity import (
    ROOT, SUBMODULE, git, identity_changes, identity_rules, product_changes, read_profile, source_errors,
)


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
        apply_changes(self.root, identity_changes(self.root, self.identity))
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
        original = re.sub(rb'namespace "[^"]+"', b'namespace "other.app"', path.read_bytes())
        path.write_bytes(original)
        with self.assertRaisesRegex(ValueError, "build.gradle"):
            identity_changes(self.root, self.identity)
        self.assertEqual(path.read_bytes(), original)

    def copy_sources(self):
        paths = set(git(ROOT, "ls-files", "-z").decode().split("\0")) | set(RENAMES.values())
        for path in paths - set(RENAMES):
            if (ROOT / path).is_file() and not (ROOT / path).is_symlink():
                (self.root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, self.root / path)
        (self.root / SUBMODULE / "src").mkdir(parents=True)
        for path in ("Cargo.toml", "src/config.rs"):
            shutil.copyfile(ROOT / SUBMODULE / path, self.root / SUBMODULE / path)

    def test_plan_transforms_unbranded_sources_before_validation(self):
        self.copy_sources()

        def reset(path, pattern, value=""):
            file = self.root / path
            file.write_text(re.sub(pattern, value, file.read_text(), flags=re.M))

        reset("Cargo.toml", r'^(license|repository) = .*\n')
        reset("src/common.rs", r"^pub\(crate\) const UPSTREAM_SOFTWARE_UPDATES:.*\n")
        reset("src/common.rs", r"!UPSTREAM_SOFTWARE_UPDATES \|\| ")
        reset("src/common.rs", r"    if !UPSTREAM_SOFTWARE_UPDATES \{[^}]+\}\n")
        reset("src/updater.rs", r"    if !crate::common::UPSTREAM_SOFTWARE_UPDATES \{[^}]+\}\n")
        reset("flutter/lib/consts.dart", r"^const kFoxxDesk.*\n")
        reset("flutter/android/app/build.gradle", r"flutterVersionCode = '\d+'", "flutterVersionCode = '1'")
        reset("flutter/android/app/build.gradle", r"flutterVersionName = '[\d.]+'", "flutterVersionName = '1.0'")
        reset(".github/workflows/flutter-build.yml", "name: foxxdesk-package-", "name: rustdesk-package-")
        lang = "src/lang/pt_BR.rs"
        reset(lang, r'\("powered_by_me", ".*"\),', '("powered_by_me", "Desenvolvido por RustDesk"),')

        changes = product_changes(self.root, self.identity)
        self.assertIn("Desenvolvido por RustDesk", (self.root / lang).read_text())
        self.assertIn("Desenvolvido por FoxxDesk", changes[lang].decode())
        self.assertEqual(source_errors(self.root, self.identity, changes), [])
        apply_changes(self.root, changes)
        self.assertEqual(source_errors(self.root, self.identity), [])
        cargo = tomllib.loads((self.root / "Cargo.toml").read_text())
        self.assertEqual(cargo["package"]["license"], "AGPL-3.0-only")
        self.assertEqual((self.root / "src/updater.rs").read_text().count("if !crate::common::UPSTREAM_SOFTWARE_UPDATES"), 5)
        self.assertEqual(product_changes(self.root, self.identity), {})

    def test_rename_and_duplicate_are_reversible_and_idempotent(self):
        self.copy_sources()
        desktop = self.root / "res/foxxdesk.desktop"
        old = self.root / "res/rustdesk.desktop"
        duplicate = self.root / "res/rustdesk.service"
        desktop.rename(old)
        original = old.read_bytes().replace(b"foxxdesk", b"rustdesk").replace(b"FoxxDesk", b"RustDesk")
        old.write_bytes(original)
        old.chmod(0o640)
        shutil.copyfile(self.root / "res/foxxdesk.service", duplicate)
        unknown = self.root / "res/rustdesk-other.desktop"
        unknown.write_bytes(b"keep")
        changes = Plan()
        changes.update(migrated_sources(self.root, self.identity, changes))
        replace = os.replace
        for failed in (old, duplicate):
            def fail(source, target):
                if source == failed:
                    raise OSError("interrupted")
                replace(source, target)

            with patch("os.replace", fail), self.assertRaisesRegex(OSError, "interrupted"):
                apply_changes(self.root, changes)
            self.assertEqual(old.read_bytes(), original)
            self.assertTrue(duplicate.is_file())
            self.assertFalse(desktop.exists())
        apply_changes(self.root, changes)
        self.assertIn("Exec=foxxdesk", desktop.read_text())
        self.assertEqual(desktop.stat().st_mode & 0o777, 0o640)
        self.assertFalse(old.exists() or duplicate.exists())
        self.assertEqual(unknown.read_bytes(), b"keep")
        self.assertEqual((changes.backup / "res/rustdesk.desktop").read_bytes(), original)
        self.assertEqual(migrated_sources(self.root, self.identity, Plan()), {})

    def test_duplicate_merge_keeps_disjoint_edits_and_rejects_overlap(self):
        base = b"Name=FoxxDesk\nComment=Remote\n"
        local = base.replace(b"Remote", b"Local")
        upstream = b"Version=1\n" + base
        self.assertEqual(merge_lines("desktop", base, local, upstream), b"Version=1\n" + local)
        with self.assertRaisesRegex(ValueError, "conflicting"):
            merge_lines("desktop", base, local, base.replace(b"Remote", b"Other"))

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
