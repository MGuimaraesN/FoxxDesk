import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import foxxdesk_release as release
from foxxdesk_artifact_audit import FORMATS, build_packages
from foxxdesk_identity import read_profile

VERSION = read_profile()[0]["version"]
TAG = f"foxxdesk-{VERSION}"
SHA = "a" * 40


def digest(data):
    return hashlib.sha256(data).hexdigest()


class FakeGitHub:
    def __init__(self):
        self.release = {"id": 1, "tag_name": TAG, "draft": False, "prerelease": False, "body": "Notes",
                        "html_url": "https://example.invalid/release", "target_commitish": SHA}
        self.assets = {}

    def add(self, name, data):
        self.assets[name] = {"name": name, "state": "uploaded", "size": len(data), "digest": f"sha256:{digest(data)}",
                             "browser_download_url": f"https://example.invalid/{name}"}

    def __call__(self, *args, stdin=None, check=True):
        output = ""
        if args[0] == "api" and "/commits/refs/tags/" in args[1]:
            output = SHA
        elif args[:3] == ("api", "--paginate", "--slurp"):
            output = json.dumps([[self.release]] if args[3].endswith("/releases?per_page=100") else [list(self.assets.values())])
        elif args[:2] == ("release", "upload"):
            path = Path(args[3])
            if path.name in self.assets and "--clobber" not in args:
                return subprocess.CompletedProcess(args, 1, "", "asset already exists")
            self.add(path.name, path.read_bytes())
        elif args[:3] == ("api", "--method", "PATCH"):
            self.release.update(json.loads(stdin))
        else:
            raise AssertionError(args)
        return subprocess.CompletedProcess(args, 0, output, "")


def fake_audit(path, identity):
    platform, kind = FORMATS.get(path.suffix.lower(), ("Linux", "Arch"))
    data = path.read_bytes()
    return {"status": "REPROVADO" if data == b"invalid" else "APROVADO", "sha256": digest(data),
            "plataforma": platform, "formato": kind, "certificados_sha256": [digest(data)],
            "assinatura": "APROVADO" if data == b"production" else "PENDENTE"}


class ReleasePublication(unittest.TestCase):
    def setUp(self):
        self.github = FakeGitHub()
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        environment = {"GITHUB_REPOSITORY": "owner/foxxdesk", "GITHUB_SERVER_URL": "https://github.com",
                       "GITHUB_RUN_ID": "7", "GITHUB_SHA": SHA}
        for patcher in (patch.dict(os.environ, environment), patch.object(release, "gh", self.github),
                        patch.object(release, "audit", fake_audit)):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(self.temp.cleanup)

    def publish(self, files, authenticode=None):
        packages = self.root / "packages"
        for name, data in files.items():
            (packages / name).parent.mkdir(parents=True, exist_ok=True)
            (packages / name).write_bytes(data)
        args = argparse.Namespace(tag=TAG, packages=packages, status=self.root / "status/group.json", authenticode=None)
        if authenticode is not None:
            args.authenticode = self.root / "windows.json"
            args.authenticode.write_text(json.dumps({"commit": SHA, "configured": True, "files": authenticode}))
        return release.publish(args), json.loads(args.status.read_text())

    def test_each_eligible_package_is_published_and_the_others_are_reported(self):
        self.github.add(f"foxxdesk-{VERSION}-aarch64.deb", b"earlier build")
        code, status = self.publish({f"foxxdesk-{VERSION}-x86_64.deb": b"deb",
                                     f"foxxdesk-{VERSION}-aarch64.deb": b"rebuilt",
                                     f"foxxdesk-{VERSION}-x86_64.exe": b"unsigned exe",
                                     f"foxxdesk-{VERSION}-aarch64.dmg": b"invalid",
                                     f"foxxdesk-{VERSION}-armv7.apk": b"invalid"})

        self.assertEqual(code, 1)
        self.assertEqual(self.github.assets[f"foxxdesk-{VERSION}-x86_64.deb"]["digest"], f"sha256:{digest(b'deb')}")
        self.assertEqual(self.github.assets[f"foxxdesk-{VERSION}-aarch64.deb"]["digest"],
                         f"sha256:{digest(b'earlier build')}")
        self.assertIn(f"foxxdesk-{VERSION}-x86_64.exe", self.github.assets)
        self.assertNotIn(f"foxxdesk-{VERSION}-aarch64.dmg", self.github.assets)
        self.assertNotIn(f"foxxdesk-{VERSION}-armv7.apk", self.github.assets)
        self.assertIn("earlier upload", status[f"foxxdesk-{VERSION}-aarch64.deb"]["note"])

    def test_finalize_rejects_another_commits_evidence(self):
        (self.root / "old.json").write_text(json.dumps({"package": {"commit": "b" * 40}}))
        with self.assertRaisesRegex(release.ReleaseError, "different commit"):
            release.finalize(argparse.Namespace(tag=TAG, status_dir=self.root, files=[]))
        self.assertEqual(self.github.assets, {})

    def test_full_release_without_production_keys(self):
        files = {name: name.encode() for name in release.required_packages(VERSION)}
        code, _ = self.publish(files)
        self.assertEqual(code, 0)
        self.assertEqual(set(self.github.assets), set(files))
        release.finalize(argparse.Namespace(tag=TAG, status_dir=self.root / "status", files=[]))
        manifest = "".join(f"{digest(files[name])}  {name}\n" for name in sorted(files)).encode()
        self.assertEqual(self.github.assets[release.SUMS]["digest"], f"sha256:{digest(manifest)}")
        body = self.github.release["body"]
        self.assertTrue(body.startswith("Notes"))
        self.assertIn("**26 of 26 packages published.**", body)
        self.assertEqual(body.count("| Windows | No verified Authenticode |"), 5)
        self.assertEqual(body.count("| Android | No (Android debug key) |"), 4)
        self.assertEqual(body.count("| macOS | No verified Developer ID and notarization |"), 2)

    def test_custom_printer_is_audited_but_only_other_packages_publish(self):
        identity = read_profile()[0] | {"printer_mode": "custom"}
        packages = build_packages(identity)
        experimental = {f"foxxdesk-{VERSION}-x86_64-experimental.{ext}" for ext in ("exe", "msi")}
        self.assertEqual(len(packages), 24)
        self.assertEqual(packages - release.required_packages(VERSION), experimental)
        with patch.object(release, "read_profile", return_value=(identity, {})):
            code, _ = self.publish({name: name.encode() for name in packages})
        self.assertEqual(code, 0)
        self.assertEqual(set(self.github.assets), packages - experimental)

    def test_signature_evidence_applies_only_to_the_verified_bytes(self):
        exe, msi, other = (f"foxxdesk-{VERSION}-{suffix}" for suffix in ("x86_64.exe", "x86_64.msi", "aarch64.exe"))
        files = {exe: b"production", msi: b"unsigned", other: b"changed",
                 f"foxxdesk-{VERSION}-universal-signed.apk": b"production", f"foxxdesk-{VERSION}-aarch64.dmg": b"production"}
        code, _ = self.publish(files, {exe: {"valid": True, "sha256": digest(files[exe])},
                                       msi: {"valid": False, "sha256": digest(files[msi])},
                                       other: {"valid": True, "sha256": digest(b"original")}})
        self.assertEqual(code, 1)
        self.assertNotIn(other, self.github.assets)
        body = self.github.release["body"]
        self.assertTrue(self.github.release["prerelease"])
        self.assertIn(f"{exe}) | Windows | Verified Authenticode |", body)
        self.assertIn(f"{msi}) | Windows | No verified Authenticode |", body)
        self.assertIn("universal.apk) | Android | Android release key |", body)
        self.assertIn("aarch64.dmg) | macOS | Developer ID and notarization |", body)


if __name__ == "__main__":
    unittest.main()
