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
from tempfile import TemporaryDirectory, mkdtemp

sys.dont_write_bytecode = True

from foxxdesk_cleanup import BACKUPS, check_references, fingerprint, migrated_sources, residuals, safe_path
from foxxdesk_identity import ROOT, SUBMODULE, git, read_profile, source_errors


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


class Plan(dict):
    def __init__(self, changes=()):
        super().__init__(changes)
        self.renames = {}
        self.removals = {}
        self.directories = []
        self.originals = {}
        self.untracked_updates = set()
        self.backup = None


def plan(root: Path) -> Plan:
    if git(root, "ls-files", "-u"):
        raise ValueError("Resolve Git conflicts before applying the rebrand")
    tracked = set(git(root, "ls-files", "-z").decode().split("\0"))
    changes = Plan()
    changes.originals["foxxdesk.toml"] = fingerprint(safe_path(root, "foxxdesk.toml"))
    safe_path(root, CONFIG)
    identity, profile = read_profile(root)
    expected = profile["checks"]["connection_sha256"]
    config = check_submodule(root, expected)
    updated = connection_config(config, profile["connection"])
    changes.update(migrated_sources(root, identity, changes))
    residuals(root, changes, tracked)
    ignore = safe_path(root, ".gitignore").read_bytes()
    rules = [b".rebrand_backup/", b"/foxxdesk.json", b"!/res/foxxdesk-banner.svg"]
    missing = [rule for rule in rules if rule not in ignore.splitlines()]
    if missing:
        newline = b"\r\n" if b"\r\n" in ignore else b"\n"
        changes[".gitignore"] = ignore + (b"" if ignore.endswith(b"\n") else newline) + newline.join(missing) + newline
    if updated != config:
        changes[CONFIG] = updated.encode("utf-8")
        manifest = (root / "foxxdesk.toml").read_bytes().decode("utf-8")
        manifest, count = re.subn(rf'(?m)^connection_sha256 = "{expected}"',
                                  f'connection_sha256 = "{connection_digest(updated)}"', manifest)
        if count != 1:
            raise ValueError("foxxdesk.toml: expected one connection_sha256 field")
        changes["foxxdesk.toml"] = manifest.encode("utf-8")

    from apply_foxxdesk_icon import (
        BANNER, ICON, OPTIONAL_EXPORTS, SOURCE, UPSTREAM_BANNER, generate, validate_destinations,
    )

    if ICON not in tracked or not safe_path(root, ICON).is_file():
        raise ValueError(f"{ICON}: untracked or missing icon destination")
    changes.originals[SOURCE] = fingerprint(safe_path(root, SOURCE))
    icons = {}
    generate(root, SOURCE, True, (255, 255, 255), False, icons, tracked=tracked)
    banner = safe_path(root, BANNER)
    if safe_path(root, UPSTREAM_BANNER).exists():
        validate_destinations(root, [UPSTREAM_BANNER])
        if banner.exists():
            changes.originals[BANNER] = fingerprint(banner)
            changes.removals[UPSTREAM_BANNER] = f"replaced by {BANNER}"
        else:
            changes.renames[BANNER] = UPSTREAM_BANNER
    if BANNER in icons:
        if banner.exists():
            changes.originals[BANNER] = fingerprint(banner)
        changes[BANNER] = icons[BANNER]
    # Only the tracked platform icons belong to the rebrand. The standalone
    # generator also exports optional artwork ignored by Git.
    changes.update((path, data) for path, data in icons.items() if path in tracked)
    # Only remove unused exports when the generator reproduced their exact bytes.
    for path in OPTIONAL_EXPORTS:
        if path not in tracked and path not in icons and safe_path(root, path).is_file():
            changes.removals[path] = "unused reproducible icon export"
    validate_plan(root, identity, changes, tracked)
    return changes


def validate_plan(root: Path, identity: dict, changes: Plan, tracked: set[str]) -> None:
    errors = source_errors(root, identity, changes)
    workflows = root / ".github/workflows"
    for workflow in sorted(workflows.glob("*.yml")):
        path = workflow.relative_to(root).as_posix()
        data = changes[path] if path in changes else workflow.read_bytes()
        for called in re.findall(r"uses: \./\.github/workflows/(\S+)", data.decode("utf-8")):
            if not (workflows / called).is_file():
                errors.append(f"{workflow.name}: missing workflow {called}")
    if errors:
        raise ValueError("\n".join(errors))

    tracked.add(CONFIG)  # Checked against the submodule index above.
    for path in changes:
        file = safe_path(root, path)
        if path in changes.renames:
            if file.exists():
                raise ValueError(f"{path}: rename destination already exists")
        elif path in changes.originals and path not in tracked and file.is_file():
            # A validated duplicate can contribute local edits before its first git add.
            changes.untracked_updates.add(path)
        elif path not in tracked or not file.is_file():
            raise ValueError(f"{path}: untracked, missing or redirected file, review the upstream layout")

    check_references(root, changes, tracked)
    safe_path(root, BACKUPS)
    for path in set(changes) | set(changes.removals) | set(changes.renames.values()):
        changes.originals[path] = fingerprint(safe_path(root, path))


def restore_directory(path, stat):
    path.mkdir()
    path.chmod(stat.st_mode)
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))


def apply_changes(root: Path, changes: dict[str, bytes]) -> None:
    if not isinstance(changes, Plan):
        changes = Plan(changes)
    if not changes and not changes.removals and not changes.directories:
        return
    for path, before in changes.originals.items():
        if fingerprint(safe_path(root, path)) != before:
            raise ValueError(f"{path}: changed after planning")
    protect = set(changes.removals) | set(changes.renames.values()) | changes.untracked_updates
    if protect:
        backups = safe_path(root, BACKUPS)
        backups.mkdir(mode=0o700, exist_ok=True)
        changes.backup = Path(mkdtemp(dir=backups))
        for path in sorted(protect):
            source = safe_path(root, path)
            backup = changes.backup / path
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, backup)
            if backup.read_bytes() != source.read_bytes():
                raise ValueError(f"{path}: backup verification failed")

    with TemporaryDirectory(dir=root) as directory, ExitStack() as rollback:
        staged = []
        for index, (path, data) in enumerate(changes.items()):
            target = safe_path(root, path)
            original = safe_path(root, changes.renames.get(path, path))
            backup = Path(directory) / f"{index}.old"
            pending = Path(directory) / f"{index}.new"
            shutil.copy2(original, backup)
            with pending.open("wb") as output:
                output.write(data)
                output.flush()
                os.fsync(output.fileno())
            shutil.copymode(original, pending)
            staged.append((target, backup, pending))
        for new, old in changes.renames.items():
            source, target = safe_path(root, old), safe_path(root, new)
            if target.exists():
                raise ValueError(f"{new}: rename target appeared")
            for parent in reversed(target.parents):
                if parent == root or root not in parent.parents or parent.exists():
                    continue
                parent.mkdir()
                rollback.callback(parent.rmdir)
            os.replace(source, target)
            rollback.callback(os.replace, target, source)
        for target, backup, pending in staged:
            safe_path(root, target.relative_to(root))
            os.replace(pending, target)
            rollback.callback(os.replace, backup, target)
        for index, path in enumerate(changes.removals):
            source = safe_path(root, path)
            pending = Path(directory) / f"{index}.removed"
            os.replace(source, pending)
            rollback.callback(os.replace, pending, source)
        for path in changes.directories:
            folder = safe_path(root, path)
            stat = folder.stat()
            folder.rmdir()
            rollback.callback(restore_directory, folder, stat)
        rollback.pop_all()


def report(changes, applied):
    for path in changes:
        if path in changes.renames:
            print("Renamed" if applied else "Would rename", changes.renames[path], "->", path)
        else:
            print("Updated" if applied else "Would update", path)
    for path, reason in changes.removals.items():
        print("Removed" if applied else "Would remove", path, f"({reason})")
    for path in changes.directories:
        print("Removed empty directory" if applied else "Would remove empty directory", path)
    if changes.backup:
        print("Verified backups", changes.backup)
    print("Preserved for compatibility: ffi.kt (ffi.FFI), librustdesk, hbb_common")
    if read_profile(ROOT)[0]["printer_mode"] == "custom":
        print("Experimental x64 printer: FoxxDeskPrinterDriver.inf, FoxxDesk v4 Printer Driver. "
              "The Windows build generates the unsigned catalog with Inf2Cat.")
    else:
        print("Original signed printer: RustDeskPrinterDriver.inf, RustDesk v4 Printer Driver")
    print(f"FoxxDesk checks passed. {len(changes) - len(changes.renames)} file(s) "
          f"{'updated' if applied else 'planned'}, 0 created outside renames, "
          f"{len(changes.renames)} rename(s), {len(changes.removals)} removal(s), "
          f"{len(changes.directories)} empty directory removal(s).")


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
        report(changes, args.in_place)
    except (OSError, KeyError, ValueError, ImportError, subprocess.CalledProcessError) as error:
        print(f"Rebrand stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
