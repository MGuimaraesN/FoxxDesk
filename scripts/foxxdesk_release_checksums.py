#!/usr/bin/env python3
"""Write a SHA-256 manifest from the GitHub release assets API."""

import json
import re
import sys


def checksum_manifest(pages):
    checksums = {}
    for page in pages:
        for asset in page:
            name = asset["name"]
            digest = asset.get("digest") or ""
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", name):
                raise ValueError(f"Unexpected release asset name: {name!r}")
            if name in checksums:
                raise ValueError(f"Duplicate release asset: {name}")
            if asset["state"] != "uploaded" or asset["size"] <= 0:
                raise ValueError(f"Release asset is incomplete: {name}")
            if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
                raise ValueError(f"Missing or invalid SHA-256: {name}")
            checksums[name] = digest.removeprefix("sha256:")

    if not checksums:
        raise ValueError("Release has no assets")
    return "".join(f"{checksums[name]}  {name}\n" for name in sorted(checksums))


if __name__ == "__main__":
    try:
        print(checksum_manifest(json.load(sys.stdin)), end="")
    except (KeyError, TypeError, ValueError) as error:
        sys.exit(f"Cannot write release checksums: {error}")
