from pathlib import Path
import json
import subprocess
import sys
import unittest


SCRIPT = Path(__file__).with_name("foxxdesk_release_checksums.py")


def make_asset(name, digest="1" * 64):
    return {"name": name, "state": "uploaded", "size": 42, "digest": f"sha256:{digest}"}


def generate_manifest(pages):
    return subprocess.run(
        [sys.executable, str(SCRIPT)], input=json.dumps(pages),
        capture_output=True, text=True, check=False,
    )


class ReleaseChecksums(unittest.TestCase):
    def test_prints_sorted_manifest_for_paginated_assets(self):
        result = generate_manifest([
            [make_asset("foxxdesk.sbom.json")],
            [make_asset("foxxdesk-1.5.4-x86_64.deb", "2" * 64)],
        ])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            f"{'2' * 64}  foxxdesk-1.5.4-x86_64.deb\n{'1' * 64}  foxxdesk.sbom.json\n",
        )

    def test_fails_when_github_did_not_finish_an_upload(self):
        result = generate_manifest([[dict(make_asset("client.apk"), state="starter")]])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("client.apk", result.stderr)

    def test_fails_when_github_did_not_return_a_digest(self):
        result = generate_manifest([[make_asset("client.apk", "")]])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("client.apk", result.stderr)
