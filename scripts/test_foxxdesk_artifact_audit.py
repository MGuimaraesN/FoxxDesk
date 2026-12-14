import struct
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from foxxdesk_artifact_audit import audit, elf_arch, InspectionError, pe_arch
from foxxdesk_identity import ROOT, archive_matches_upstream, read_profile, source_errors


class ArtifactAudit(unittest.TestCase):
    def test_native_headers_report_the_embedded_architecture(self):
        elf = bytearray(64)
        elf[:6] = b"\x7fELF\x01\x01"
        struct.pack_into("<H", elf, 18, 40)
        self.assertEqual(elf_arch(elf), "armv7")
        exe = bytearray(128)
        exe[:2] = b"MZ"
        struct.pack_into("<I", exe, 60, 64)
        exe[64:68] = b"PE\0\0"
        struct.pack_into("<H", exe, 68, 0xAA64)
        self.assertEqual(pe_arch(exe), "aarch64")
        with self.assertRaises(InspectionError):
            pe_arch(b"merely renamed.exe")

    def test_rejects_a_package_whose_name_disagrees_with_its_contents(self):
        identity, _ = read_profile()
        with TemporaryDirectory() as directory:
            path = Path(directory) / f"foxxdesk-{identity['version']}-x86_64.deb"
            path.write_bytes(b"fixture")
            with patch.dict("foxxdesk_artifact_audit.INSPECTORS", {"DEB": lambda *_: ("aarch64", identity["version"])}):
                report = audit(path, identity)
            self.assertEqual(report["status"], "REPROVADO")
            self.assertEqual(report["arquitetura"], "aarch64")

    def test_official_identity_is_present_in_the_source_and_all_languages(self):
        identity, _ = read_profile()
        self.assertEqual(source_errors(ROOT, identity), [])

    def test_archive_validation_checks_files_untouched_by_the_rebrand(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            upstream = root / "upstream"
            extracted = root / "extracted"
            for tree in (upstream, extracted):
                tree.mkdir()
                (tree / "README.md").write_text("Reviewed content\n")
            subprocess.run(["git", "init", "-q", str(upstream)], check=True)
            subprocess.run(["git", "-C", str(upstream), "add", "README.md"], check=True)
            subprocess.run([
                "git", "-C", str(upstream), "-c", "user.name=Test",
                "-c", "user.email=test@example.invalid", "commit", "-qm", "Fixture",
            ], check=True)
            archive_matches_upstream(extracted, upstream, "HEAD")
            (extracted / "README.md").write_text("Different content\n")
            with self.assertRaisesRegex(ValueError, "differs from the verified RustDesk tag"):
                archive_matches_upstream(extracted, upstream, "HEAD")
