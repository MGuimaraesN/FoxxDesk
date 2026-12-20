#!/usr/bin/env python3
"""Check or apply FoxxDesk branding after merging upstream into the fork."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True

from foxxdesk_identity import ROOT, SUBMODULE, git, identity_changes, read_profile, source_errors


def connection_digest(config: str) -> str:
    fields = re.findall(
        r"pub static ref DEFAULT_SETTINGS:.*?;|pub const (?:WS_)?(?:RENDEZVOUS|RELAY)_PORT:.*?;",
        config, re.S,
    )
    return hashlib.sha256("\n".join(fields).encode()).hexdigest()


def check_submodule(root: Path, expected: str) -> None:
    module = root / SUBMODULE
    entry = git(root, "ls-files", "--stage", "--", str(SUBMODULE)).split()
    if len(entry) != 4 or entry[0] != b"160000" or not (module / ".git").exists():
        raise ValueError(f"{SUBMODULE}: initialize the pinned Git submodule")
    if git(module, "rev-parse", "HEAD").strip() != entry[1] or git(module, "status", "--porcelain", "-uno"):
        raise ValueError(f"{SUBMODULE}: checkout differs from the staged gitlink")
    config = (module / "src/config.rs").read_text(encoding="utf-8")
    if connection_digest(config) != expected:
        raise ValueError(f"{SUBMODULE}: connection defaults or ports changed, review the fork")


def plan(root: Path) -> dict[str, bytes]:
    if git(root, "ls-files", "-u"):
        raise ValueError("Resolve Git conflicts before applying the rebrand")
    identity, profile = read_profile(root)
    check_submodule(root, profile["checks"]["connection_sha256"])
    changes = identity_changes(root, identity)
    errors = source_errors(root, identity, changes)
    workflows = root / ".github/workflows"
    for workflow in sorted(workflows.glob("*.yml")):
        for called in re.findall(r"uses: \./\.github/workflows/(\S+)", workflow.read_text(encoding="utf-8")):
            if not (workflows / called).is_file():
                errors.append(f"{workflow.name}: missing workflow {called}")
    if errors:
        raise ValueError("\n".join(errors))

    from apply_foxxdesk_icon import generate

    icon = "res/icon.png"
    if hashlib.sha256((root / icon).read_bytes()).hexdigest() != profile["checks"]["icon_sha256"]:
        raise ValueError(f"{icon}: unexpected source image, review the logo before regenerating icons")
    icons = {}
    report, stats, _ = generate(root, icon, True, (255, 255, 255), False, icons)
    if stats["errors"]:
        raise ValueError("\n".join(line for line in report if "ERRO" in line))
    # Only the tracked platform icons belong to the rebrand. The standalone
    # generator also exports optional artwork ignored by Git.
    tracked = set(git(root, "ls-files", "-z").decode().split("\0"))
    changes.update((path, data) for path, data in icons.items() if path in tracked)
    for path in changes:
        file = root / path
        if path not in tracked or not file.is_file() or file.resolve() != file:
            raise ValueError(f"{path}: untracked, missing or redirected file, review the upstream layout")
    return changes


def apply_changes(root: Path, changes: dict[str, bytes]) -> None:
    if not changes:
        return
    with TemporaryDirectory(dir=root) as directory, ExitStack() as rollback:
        staged = []
        for index, (path, data) in enumerate(changes.items()):
            target = root / path
            backup = Path(directory) / f"{index}.old"
            pending = Path(directory) / f"{index}.new"
            shutil.copy2(target, backup)
            with pending.open("wb") as output:
                output.write(data)
                output.flush()
                os.fsync(output.fileno())
            shutil.copymode(target, pending)
            staged.append((target, backup, pending))
        for target, backup, pending in staged:
            os.replace(pending, target)
            rollback.callback(os.replace, backup, target)
        rollback.pop_all()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="List planned edits without writing files")
    mode.add_argument("--in-place", action="store_true", help="Apply validated edits in this checkout")
    args = parser.parse_args()
    try:
        changes = plan(ROOT)
        if args.in_place:
            apply_changes(ROOT, changes)
        for path in changes:
            print("Updated" if args.in_place else "Would update", path)
        print(f"FoxxDesk checks passed. {len(changes)} file(s) {'updated' if args.in_place else 'planned'}.")
    except (OSError, KeyError, ValueError, ImportError, subprocess.CalledProcessError) as error:
        print(f"Rebrand stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
