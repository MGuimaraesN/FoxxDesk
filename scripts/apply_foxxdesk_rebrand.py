#!/usr/bin/env python3
"""Apply the FoxxDesk identity and patches to a checkout already merged with vendor/rustdesk, then validate it.

Run it only after `git merge vendor/rustdesk` is resolved by hand. It never merges, extracts an
upstream ZIP or resolves a conflict, and it stops at the first patch that does not apply.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib

from foxxdesk_identity import ROOT, SUBMODULE, apply_identity, git, read_profile, source_errors

OVERLAY = Path("overlay/MANIFEST")
SERIES = Path("patches/series.toml")
STATUSES = ("apply", "pending-review")


class RebrandError(ValueError):
    pass


def merged_vendor(root: Path, vendor_ref: str) -> str:
    try:
        git(root, "rev-parse", "--verify", "--quiet", f"{vendor_ref}^{{commit}}")
    except subprocess.CalledProcessError:
        raise RebrandError(f"{vendor_ref} not found. Fetch it: git fetch origin vendor/rustdesk:vendor/rustdesk") from None
    heads = ["HEAD"]
    try:
        git(root, "rev-parse", "--verify", "--quiet", "MERGE_HEAD")
        heads.append("MERGE_HEAD")
    except subprocess.CalledProcessError:
        pass
    try:
        return git(root, "merge-base", vendor_ref, *heads).decode().strip()
    except subprocess.CalledProcessError:
        raise RebrandError(f"This checkout does not contain {vendor_ref}. Merge it (not squash or rebase) first.") from None


def unmerged_paths(root: Path) -> list[str]:
    return git(root, "diff", "--name-only", "--diff-filter=U").decode().split()


def overlay_paths(root: Path) -> list[str]:
    lines = (root / OVERLAY).read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


def overlay_errors(root: Path, vendor: str) -> list[str]:
    paths = overlay_paths(root)
    errors = [f"{path}: listed in {OVERLAY} but missing" for path in paths if not (root / path).exists()]
    inherited = git(root, "ls-tree", "-r", "--name-only", vendor, "--", *paths).decode().splitlines()
    errors += [f"{path}: exists in vendor/rustdesk, so it is no longer FoxxDesk-only. Remove it from {OVERLAY} "
               "and keep it as an inherited file, or move the FoxxDesk file" for path in inherited]
    return errors


def load_series(root: Path) -> list[dict]:
    with (root / SERIES).open("rb") as file:
        entries = tomllib.load(file).get("patch", [])
    for entry in entries:
        if set(entry) != {"file", "source", "output", "status"} or entry["status"] not in STATUSES:
            raise RebrandError(f"{SERIES}: each patch needs file, source, output and status ({' or '.join(STATUSES)})")
        if entry["source"] == entry["output"]:
            raise RebrandError(f"{SERIES}: {entry['file']} must write to a file other than its source")
    return entries


def pristine_source(root: Path, vendor: str, entry: dict) -> bytes:
    pristine = git(root, "show", f"{vendor}:{entry['source']}")
    if (root / entry["source"]).read_bytes() != pristine:
        raise RebrandError(
            f"{entry['source']} differs from vendor/rustdesk ({vendor[:12]}). It must stay identical to upstream: "
            f"make FoxxDesk changes in {entry['output']} and record them with --update-patches.")
    return pristine


def apply_patch(root: Path, vendor: str, entry: dict) -> bool:
    patch = (root / "patches" / entry["file"]).resolve()
    pristine = pristine_source(root, vendor, entry)
    with tempfile.TemporaryDirectory(prefix="foxxdesk-patch-") as directory:
        work = Path(directory)
        (work / entry["source"]).parent.mkdir(parents=True, exist_ok=True)
        (work / entry["source"]).write_bytes(pristine)
        try:
            git(work, "apply", "--whitespace=nowarn", str(patch))
        except subprocess.CalledProcessError as error:
            base = re.search(rb"^index ([0-9a-f]{40})\.\.", patch.read_bytes(), re.M)
            hint = ""
            if base:
                hint = (f"\nTo port the FoxxDesk changes by hand:\n"
                        f"  git cat-file blob {base[1].decode()} > /tmp/foxxdesk-base\n"
                        f"  git merge-file {entry['output']} /tmp/foxxdesk-base {entry['source']}\n"
                        f"Resolve the conflict markers, review the file, then run --update-patches.")
            raise RebrandError(f"patches/{entry['file']} does not apply to {entry['source']}:\n"
                               f"{error.stderr.decode().strip()}{hint}") from None
        result = (work / entry["source"]).read_bytes()
    output = root / entry["output"]
    if output.is_file() and output.read_bytes() == result:
        return False
    output.write_bytes(result)
    return True


def diff_patch(pristine: bytes, output: bytes, path: str) -> bytes:
    with tempfile.TemporaryDirectory(prefix="foxxdesk-patch-") as directory:
        work = Path(directory)
        for side, data in (("a", pristine), ("b", output)):
            (work / side / path).parent.mkdir(parents=True, exist_ok=True)
            (work / side / path).write_bytes(data)
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        result = subprocess.run(
            ["git", "-C", str(work), "diff", "--no-index", "--no-color", "--no-ext-diff", "--no-textconv",
             "--full-index", "--diff-algorithm=myers", "-U3", "--src-prefix=", "--dst-prefix=",
             f"a/{path}", f"b/{path}"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
        )
    if result.returncode not in (0, 1):
        raise RebrandError(result.stderr.decode().strip())
    return result.stdout


def apply_icons(root: Path) -> list[str]:
    try:
        import apply_foxxdesk_icon
    except ModuleNotFoundError as error:
        raise RebrandError(f"{error}. Install it: pip install -r scripts/rebrand_requirements.txt") from None
    report, stats, _ = apply_foxxdesk_icon.generate(root, "res/icon.png", False, (255, 255, 255), False)
    if stats["errors"]:
        raise RebrandError("Icon generation failed:\n" + "\n".join(line for line in report if "ERRO" in line))
    return [match[1] for line in report if (match := re.match(r"- (?:atualizado|criado): `([^`]+)`", line))]


def validation_errors(root: Path, identity: dict) -> list[str]:
    errors = source_errors(root, identity)
    status = git(root, "submodule", "status", "--", SUBMODULE.as_posix()).decode()
    if not status.startswith(" "):
        errors.append(f"{SUBMODULE}: run git submodule update --init and resolve its gitlink separately ({status.strip()})")
    workflows = root / ".github/workflows"
    for workflow in sorted(workflows.glob("*.yml")):
        for called in re.findall(r"uses: \./\.github/workflows/(\S+)", workflow.read_text(encoding="utf-8")):
            if not (workflows / called).is_file():
                errors.append(f"{workflow.relative_to(root)}: calls missing workflow {called}")
    return errors


def warn(message: str) -> None:
    print(f"::warning::{message}" if os.environ.get("GITHUB_ACTIONS") else f"WARNING: {message}", file=sys.stderr)


def rebrand(root: Path, vendor_ref: str) -> list[tuple[str, str, str]]:
    unmerged = unmerged_paths(root)
    if unmerged:
        raise RebrandError("Resolve the merge conflicts first: " + ", ".join(unmerged))
    vendor = merged_vendor(root, vendor_ref)
    identity, _ = read_profile(root)
    rows = [("Vendor", vendor[:12], "merged base")]

    changed = apply_identity(root, identity) + apply_icons(root)
    rows += [("Identity", path, "updated") for path in changed] or [("Identity", "foxxdesk.toml", "already applied")]

    errors = overlay_errors(root, vendor)
    if errors:
        raise RebrandError("Overlay check failed:\n" + "\n".join(errors))
    rows.append(("Overlay", f"{len(overlay_paths(root))} paths in {OVERLAY}", "FoxxDesk-only, present"))

    for entry in load_series(root):
        target = f"patches/{entry['file']} -> {entry['output']}"
        if entry["status"] == "pending-review":
            pristine_source(root, vendor, entry)
            warn(f"patches/{entry['file']} is pending review and was not applied; {entry['output']} is unchanged")
            rows.append(("Patch", target, "PENDING REVIEW, not applied"))
        else:
            rows.append(("Patch", target, "updated" if apply_patch(root, vendor, entry) else "applied, no changes"))

    errors = validation_errors(root, identity)
    if errors:
        raise RebrandError("Validation failed:\n" + "\n".join(errors))
    rows.append(("Validation", "identity, translations, submodule, workflow calls", "passed"))
    return rows


def update_patches(root: Path, vendor_ref: str) -> list[tuple[str, str, str]]:
    vendor = merged_vendor(root, vendor_ref)
    rows = []
    for entry in load_series(root):
        patch = root / "patches" / entry["file"]
        data = diff_patch(pristine_source(root, vendor, entry), (root / entry["output"]).read_bytes(), entry["source"])
        changed = not patch.is_file() or patch.read_bytes() != data
        if changed:
            patch.write_bytes(data)
        rows.append(("Patch", f"{entry['output']} -> patches/{entry['file']}", "rewritten" if changed else "unchanged"))
        if entry["status"] == "pending-review":
            warn(f"patches/{entry['file']} is still pending review: set its status to apply in {SERIES} once reviewed")
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--in-place", action="store_true", help="Apply identity and patches to this checkout and validate it")
    mode.add_argument("--update-patches", action="store_true",
                      help="Record the reviewed output files of patches/series.toml as their patches")
    parser.add_argument("--vendor-ref", default="vendor/rustdesk", help="Branch holding the unmodified RustDesk ZIPs")
    args = parser.parse_args()
    try:
        rows = rebrand(ROOT, args.vendor_ref) if args.in_place else update_patches(ROOT, args.vendor_ref)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        detail = getattr(error, "stderr", None)
        print(f"Rebrand stopped: {error}", file=sys.stderr)
        if detail:
            print(detail.decode().strip(), file=sys.stderr)
        return 1
    print("| Step | File | Result |\n| --- | --- | --- |")
    for row in rows:
        print("| " + " | ".join(row) + " |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
