#!/usr/bin/env python3
"""Check or apply FoxxDesk branding after merging upstream into the fork."""
from __future__ import annotations

import argparse
import base64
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


CONFIG = (SUBMODULE / "src/config.rs").as_posix()
CONNECTION_KEYS = {
    "id_server": "custom-rendezvous-server",
    "relay_server": "relay-server",
    "api_server": "api-server",
    "public_key": "key",
}


def connection_digest(config: str) -> str:
    fields = re.findall(
        r"pub static ref DEFAULT_SETTINGS:.*?;|pub const (?:WS_)?(?:RENDEZVOUS|RELAY)_PORT:.*?;",
        config.replace("\r\n", "\n"), re.S,
    )
    return hashlib.sha256("\n".join(fields).encode()).hexdigest()


def connection_config(config: str, connection: dict) -> str:
    if (not isinstance(connection, dict) or connection.keys() != CONNECTION_KEYS.keys()
            or not all(isinstance(value, str) for value in connection.values())):
        raise ValueError("Expected exactly four public string fields in [connection]")
    host = r"(?:[a-zA-Z0-9_.-]+|\[[0-9a-fA-F:.]+\])(?::([0-9]{1,5}))?"
    for field in ("id_server", "relay_server", "api_server"):
        if field == "api_server" and not connection[field]:
            continue
        pattern = rf"https?://{host}/?" if field == "api_server" else host
        match = re.fullmatch(pattern, connection[field])
        if not match or (match[1] and not 1 <= int(match[1]) <= 65535):
            raise ValueError(f"connection.{field}: expected a public endpoint without credentials")
    key = connection["public_key"]
    if not re.fullmatch(r"[A-Za-z0-9+/]{43}=", key) or base64.b64encode(base64.b64decode(key)).decode() != key:
        raise ValueError("connection.public_key: expected a base64-encoded 32-byte public key")

    blocks = re.findall(r"pub static ref DEFAULT_SETTINGS:.*?;", config, re.S)
    if len(blocks) != 1:
        raise ValueError(f"{CONFIG}: expected one DEFAULT_SETTINGS block")
    block = blocks[0]
    api = connection["api_server"]
    for field, option in CONNECTION_KEYS.items():
        value = connection[field]
        row = rf'^([ \t]*)\("{option}"\.to_owned\(\), "([^"\\\r\n]*)"\.to_owned\(\)\),(\r?\n)'
        matches = list(re.finditer(row, block, re.M))
        if option == "api-server" and '("api-server"' not in block:
            continue
        if len(matches) != 1 or block.count(f'("{option}"') != 1:
            raise ValueError(f"{CONFIG}: missing or unexpected {option} entry")
        match = matches[0]
        if option == "api-server" and not value:
            block = block[:match.start()] + block[match.end():]
            continue
        if option == "relay-server" and api and '("api-server"' not in block:
            line = f'{match[1]}("api-server".to_owned(), "{api}".to_owned()),{match[3]}'
            block = block[:match.end()] + line + block[match.end():]
        block = block[:match.start(2)] + value + block[match.end(2):]
    return config.replace(blocks[0], block, 1)


def check_submodule(root: Path, expected: str) -> str:
    module = root / SUBMODULE
    entry = git(root, "ls-files", "--stage", "--", str(SUBMODULE)).split()
    if len(entry) != 4 or entry[0] != b"160000" or not (module / ".git").exists():
        raise ValueError(f"{SUBMODULE}: initialize the pinned Git submodule")
    status = git(module, "status", "--porcelain", "-uno")
    if git(module, "rev-parse", "HEAD").strip() != entry[1] or status not in (b"", b" M src/config.rs\n"):
        raise ValueError(f"{SUBMODULE}: checkout differs from the staged gitlink")
    target = root / CONFIG
    if target.resolve() != target or not git(module, "ls-files", "--", "src/config.rs"):
        raise ValueError(f"{CONFIG}: untracked or redirected file")
    config = target.read_bytes().decode("utf-8")
    if connection_digest(config) != expected:
        raise ValueError(f"{SUBMODULE}: connection defaults or ports changed, review the fork")
    if status:
        # A previous application can leave only the checksum-protected defaults dirty.
        pinned = git(module, "show", "HEAD:src/config.rs").decode("utf-8")
        connection = read_profile(root)[1]["connection"]
        if (connection_config(config.replace("\r\n", "\n"), connection) != connection_config(pinned, connection)
                or git(module, "diff", "--summary")):
            raise ValueError(f"{CONFIG}: unexpected local changes")
    return config


def plan(root: Path) -> dict[str, bytes]:
    if git(root, "ls-files", "-u"):
        raise ValueError("Resolve Git conflicts before applying the rebrand")
    identity, profile = read_profile(root)
    expected = profile["checks"]["connection_sha256"]
    config = check_submodule(root, expected)
    updated = connection_config(config, profile["connection"])
    changes = identity_changes(root, identity)
    if updated != config:
        changes[CONFIG] = updated.encode("utf-8")
        manifest = (root / "foxxdesk.toml").read_bytes().decode("utf-8")
        manifest, count = re.subn(rf'(?m)^connection_sha256 = "{expected}"',
                                  f'connection_sha256 = "{connection_digest(updated)}"', manifest)
        if count != 1:
            raise ValueError("foxxdesk.toml: expected one connection_sha256 field")
        changes["foxxdesk.toml"] = manifest.encode("utf-8")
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
    tracked.add(CONFIG)  # Checked against the submodule index above.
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
