#!/usr/bin/env python3
"""Prepare the reviewed FoxxDesk source and its pinned hbb_common."""
from __future__ import annotations

import argparse
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

from foxxdesk_identity import apply_reviewed_version


def extract_upstream(archive: Path, target: Path) -> None:
    with ZipFile(archive) as source:
        roots = [PurePosixPath(entry.filename).parent for entry in source.infolist()
                 if PurePosixPath(entry.filename).name == "Cargo.toml"
                 and len(PurePosixPath(entry.filename).parts) <= 2]
        if len(roots) != 1:
            raise ValueError("Expected one RustDesk project root in the ZIP")
        for entry in source.infolist():
            name = entry.orig_filename
            parts = name.rstrip("/").split("/")
            if any(part in ("", ".", "..") or part.casefold() == ".git" for part in parts):
                raise ValueError(f"Unexpected archive path: {name!r}")
            if any(character in name for character in ("\\", ":", "\0")):
                raise ValueError(f"Unexpected archive path: {name!r}")
            path = PurePosixPath(name)
            if not path.is_relative_to(roots[0]):
                raise ValueError(f"Unexpected path outside the archive root: {name!r}")
            destination = target / path.relative_to(roots[0])
            mode = entry.external_attr >> 16
            if stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise ValueError(f"Unexpected archive member type: {name!r}")
            if entry.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            with source.open(entry) as data, destination.open("xb") as file:
                shutil.copyfileobj(data, file)
            if mode & 0o111:
                destination.chmod(destination.stat().st_mode | 0o111)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, help="Source directory or new output directory for --archive")
    parser.add_argument("--archive", type=Path, help="Official RustDesk source ZIP")
    parser.add_argument("--source-revision", help="Full SHA of the reviewed FoxxDesk commit")
    parser.add_argument("--verbose", action="store_true", help="Show file changes in both repositories")
    parser.add_argument("--yes", action="store_true", help="Apply without prompting")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Validate without writing to the target")
    mode.add_argument("--apply", action="store_true", help="Apply the reviewed changes")
    args = parser.parse_args()

    if args.archive and args.target is None:
        parser.error("--archive requires --target")
    target = (args.target or Path.cwd()).expanduser().resolve()
    if args.archive and target.exists():
        parser.error("--archive requires an unused output path")
    if args.apply and not args.yes:
        if input(f"Apply the reviewed FoxxDesk sources to {target}? Type SIM: ").strip() != "SIM":
            return 1

    try:
        options = dict(source_revision=args.source_revision, verbose=args.verbose)
        if args.archive is None:
            return apply_reviewed_version(target, args.apply, **options)
        with tempfile.TemporaryDirectory(prefix=".foxxdesk-rebrand-", dir=target.parent if args.apply else None) as directory:
            extracted = Path(directory) / "source"
            extracted.mkdir()
            extract_upstream(args.archive.expanduser(), extracted)
            result = apply_reviewed_version(extracted, args.apply, verify_archive=True, **options)
            if args.apply and result == 0:
                if target.exists():
                    raise ValueError(f"Output already exists: {target}")
                extracted.rename(target)
                print(f"FoxxDesk sources ready in {target}")
            return result
    except (BadZipFile, KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Rebrand failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
