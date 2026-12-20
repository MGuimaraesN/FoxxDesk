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
from foxxdesk_artifact_audit import FORMATS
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
    platform, kind = FORMATS[path.suffix.lower()]
    return {"status": "APROVADO", "sha256": digest(path.read_bytes()), "plataforma": platform, "formato": kind,
            "assinatura": "PENDENTE" if platform == "Windows" else "NÃO APLICÁVEL"}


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

    def publish(self, files):
        packages = self.root / "packages"
        for name, data in files.items():
            (packages / name).parent.mkdir(parents=True, exist_ok=True)
            (packages / name).write_bytes(data)
        args = argparse.Namespace(tag=TAG, packages=packages, status=self.root / "status/group.json", authenticode=None)
        return release.publish(args), json.loads(args.status.read_text())

    def test_each_eligible_package_is_published_and_the_others_are_reported(self):
        self.github.add(f"foxxdesk-{VERSION}-aarch64.deb", b"earlier build")
        code, status = self.publish({f"foxxdesk-{VERSION}-x86_64.deb": b"deb",
                                     f"foxxdesk-{VERSION}-aarch64.deb": b"rebuilt",
                                     f"foxxdesk-{VERSION}-x86_64.exe": b"unsigned exe",
                                     f"foxxdesk-{VERSION}-aarch64.dmg": b"unapproved dmg"})

        self.assertEqual(code, 0)
        self.assertEqual(self.github.assets[f"foxxdesk-{VERSION}-x86_64.deb"]["digest"], f"sha256:{digest(b'deb')}")
        self.assertEqual(self.github.assets[f"foxxdesk-{VERSION}-aarch64.deb"]["digest"],
                         f"sha256:{digest(b'earlier build')}")
        self.assertNotIn(f"foxxdesk-{VERSION}-x86_64.exe", self.github.assets)
        self.assertNotIn(f"foxxdesk-{VERSION}-aarch64.dmg", self.github.assets)
        self.assertEqual(status[f"foxxdesk-{VERSION}-x86_64.exe"]["reason"], release.WINDOWS_UNCONFIGURED)
        self.assertIn("earlier upload", status[f"foxxdesk-{VERSION}-aarch64.deb"]["note"])

    def test_finalize_rejects_another_commits_evidence(self):
        (self.root / "old.json").write_text(json.dumps({"package": {"commit": "b" * 40}}))
        with self.assertRaisesRegex(release.ReleaseError, "different commit"):
            release.finalize(argparse.Namespace(tag=TAG, status_dir=self.root, files=[]))
        self.assertEqual(self.github.assets, {})

    def test_release_lists_checksums_and_pending_packages_as_prerelease(self):
        self.publish({f"foxxdesk-{VERSION}-x86_64.deb": b"deb", f"foxxdesk-{VERSION}-x86_64.exe": b"unsigned exe"})
        pending = release.refresh(TAG, {}, final=True)

        manifest = f"{digest(b'deb')}  foxxdesk-{VERSION}-x86_64.deb\n".encode()
        self.assertEqual(self.github.assets[release.SUMS]["digest"], f"sha256:{digest(manifest)}")
        self.assertEqual(len(pending), 25)
        self.assertTrue(self.github.release["prerelease"])
        body = self.github.release["body"]
        self.assertTrue(body.startswith("Notes"))
        self.assertIn("**1 of 26 packages published.**", body)
        self.assertIn(f"| foxxdesk-{VERSION}-x86_64.exe | Windows | {release.WINDOWS_UNCONFIGURED}", body)


if __name__ == "__main__":
    unittest.main()
