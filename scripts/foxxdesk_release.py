#!/usr/bin/env python3
"""Create or reuse the FoxxDesk release of a commit and publish each eligible package to it.

prepare   resolve the tag for this commit, create the tag and prerelease if needed, attach sources
publish   audit one group of packages, apply the signing policy and upload each eligible file
finalize  rewrite SHA256SUMS and the release status from the assets and the run's status records

A package is uploaded once. A name that is already on the release is never replaced, so a tag
always describes one commit and earlier approved files are kept.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from foxxdesk_artifact_audit import FORMATS, PASS, audit, required_packages
from foxxdesk_identity import ROOT, read_profile
from foxxdesk_release_checksums import checksum_manifest

SUMS = "SHA256SUMS"
BEGIN, END = "<!-- foxxdesk-status:begin -->", "<!-- foxxdesk-status:end -->"
DATA = re.compile(r"<!-- foxxdesk-status-data (\{.*?\}) -->", re.S)
PUBLISHED = "published"


class ReleaseError(RuntimeError):
    pass


def gh(*args: str, stdin: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True, check=False)
    if check and result.returncode:
        raise ReleaseError(f"gh {' '.join(args[:3])}: {result.stderr.strip()}")
    return result


def repo() -> str:
    return os.environ["GITHUB_REPOSITORY"]


def run_url() -> str:
    return f"{os.environ['GITHUB_SERVER_URL']}/{repo()}/actions/runs/{os.environ['GITHUB_RUN_ID']}"


def tag_commit(tag: str) -> str | None:
    result = gh("api", f"repos/{repo()}/commits/refs/tags/{tag}", "--jq", ".sha", check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def find_release(tag: str) -> dict | None:
    pages = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo()}/releases?per_page=100").stdout)
    matches = [release for page in pages for release in page if release["tag_name"] == tag]
    if len(matches) > 1:
        raise ReleaseError(f"More than one release uses {tag}; remove the duplicate first")
    return matches[0] if matches else None


def release_assets(release: dict) -> dict[str, dict]:
    pages = json.loads(gh("api", "--paginate", "--slurp",
                          f"repos/{repo()}/releases/{release['id']}/assets?per_page=100").stdout)
    return {asset["name"]: asset for page in pages for asset in page}


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def canonical_name(name: str) -> str:
    return name.removesuffix("-signed.apk") + ".apk" if name.endswith("-signed.apk") else name


def version_of(tag: str) -> str:
    match = re.fullmatch(r"foxxdesk-(\d+\.\d+\.\d+)(?:-[1-9][0-9]*)?", tag)
    if not match:
        raise ReleaseError(f"Release tags have the form foxxdesk-<version> or foxxdesk-<version>-<build>: {tag}")
    return match[1]


def source_version() -> str:
    found = [
        re.search(r'^version = "(\d+\.\d+\.\d+)"$', (ROOT / "Cargo.toml").read_text(), re.M),
        re.search(r"^version: (\d+\.\d+\.\d+)\+\d+$", (ROOT / "flutter/pubspec.yaml").read_text(), re.M),
        re.search(r'^  VERSION: "(\d+\.\d+\.\d+)"$', (ROOT / ".github/workflows/flutter-build.yml").read_text(), re.M),
    ]
    versions = {match[1] for match in found if match} | {read_profile()[0]["version"]}
    if not all(found) or len(versions) != 1:
        raise ReleaseError("foxxdesk.toml, Cargo, Flutter and the platform workflow must have the same version")
    return versions.pop()


def upload(tag: str, release: dict, path: Path, name: str) -> tuple[str, str]:
    """Upload a file under name unless the release has it. Returns (sha256 on the release, note)."""
    digest = sha256(path)
    existing = release_assets(release).get(name)
    if existing is None:
        with tempfile.TemporaryDirectory() as staging:
            staged = Path(staging) / name
            shutil.copyfile(path, staged)
            result = gh("release", "upload", tag, str(staged), "--repo", repo(), check=False)
        for _ in range(5):
            existing = release_assets(release).get(name)
            if existing is None or existing.get("digest"):
                break
            time.sleep(3)
        if existing is None or existing.get("state") != "uploaded":
            raise ReleaseError(f"Upload of {name} failed: {result.stderr.strip()}")
    published = (existing.get("digest") or "").removeprefix("sha256:")
    if published == digest:
        return published, ""
    return published, f"The release keeps the earlier upload; this build ({digest[:12]}) differs and was not uploaded"


def write_output(**values: str) -> None:
    if path := os.environ.get("GITHUB_OUTPUT"):
        with open(path, "a") as output:
            for key, value in values.items():
                print(f"{key}={value}", file=output)


def prepare(args: argparse.Namespace) -> None:
    version, sha = source_version(), os.environ["GITHUB_SHA"]
    explicit = args.tag or (os.environ.get("GITHUB_REF_NAME", "") if os.environ.get("GITHUB_REF_TYPE") == "tag" else "")
    candidates = [explicit] if explicit else [f"foxxdesk-{version}"] + [f"foxxdesk-{version}-{n}" for n in range(1, 100)]
    for tag in candidates:
        if version_of(tag) != version:
            raise ReleaseError(f"{tag} does not match source version {version}")
        commit = tag_commit(tag)
        if commit is None:
            created = gh("api", "--method", "POST", f"repos/{repo()}/git/refs", "-f", f"ref=refs/tags/{tag}",
                         "-f", f"sha={sha}", check=False)
            commit = tag_commit(tag)
            if commit is None:
                raise ReleaseError(f"Cannot create tag {tag}: {created.stderr.strip()}")
        if commit == sha:
            break
        if explicit:
            raise ReleaseError(f"{tag} identifies commit {commit}; this run builds {sha}. "
                               "Run on that commit, or leave release_tag empty to use a new tag.")
    else:
        raise ReleaseError("No free release tag for this version")

    release = find_release(tag)
    if release and re.fullmatch(r"[0-9a-f]{40}", release.get("target_commitish", "")) and release["target_commitish"] != sha:
        raise ReleaseError(f"The release for {tag} targets {release['target_commitish']}, not {sha}")
    if release is None:
        notes = f"{BEGIN}\nThe packages are being built and published as each one passes its checks.\n{END}\n"
        created = gh("release", "create", tag, "--repo", repo(), "--verify-tag", "--prerelease",
                     "--title", f"FoxxDesk {version}", "--notes", notes, "--generate-notes", check=False)
        # The release list lags a few seconds behind a newly created release.
        for _ in range(10):
            if release := find_release(tag):
                break
            time.sleep(3)
        if release is None:
            raise ReleaseError(f"Cannot create the release for {tag}: {created.stderr.strip()}")
    if release["draft"]:
        gh("api", "--method", "PATCH", f"repos/{repo()}/releases/{release['id']}", "-F", "draft=false", "-F", "prerelease=true")
        release = find_release(tag)
    for path in args.files:
        _, note = upload(tag, release, path, path.name)
        if note:
            print(f"::notice::{path.name}: {note}")
    print(f"Release {release['html_url']} for commit {sha}")
    write_output(tag=tag)


def platform_of(name: str) -> str:
    if name.endswith(".pkg.tar.zst"):
        return "Linux"
    return FORMATS.get(Path(name).suffix.lower(), ("Other", ""))[0]


def authenticode_records(path: Path | None) -> dict | None:
    """None when no approved Windows certificate is configured, else name -> verification record."""
    if path is None or not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if data.get("commit") != os.environ["GITHUB_SHA"]:
        raise ReleaseError("Authenticode results belong to a different commit")
    return data["files"] if data.get("configured") else None


def published_certificates(tag: str, release: dict, assets: dict, identity: dict) -> set[str] | None:
    with tempfile.TemporaryDirectory() as directory:
        for apk in sorted(name for name in assets if name.endswith(".apk")):
            gh("release", "download", tag, "--repo", repo(), "--pattern", apk, "--dir", directory)
            record = audit(Path(directory) / apk, identity)
            if record["status"] != PASS:
                raise ReleaseError(f"Cannot verify previously published APK: {apk}")
            if record["assinatura"] == PASS:
                return set(record["certificados_sha256"])
    return None


def production_signature(path: Path, record: dict, authenticode: dict | None) -> str:
    if record["plataforma"] == "Windows":
        verified = (authenticode or {}).get(path.name)
        if verified and verified.get("sha256") != record["sha256"]:
            raise ReleaseError("Package SHA-256 differs from the Authenticode report")
        if verified and verified.get("valid") is True:
            return "Verified Authenticode"
        if authenticode is not None:
            reason = (verified or {}).get("reason") or "no result for this file"
            print(f"::warning::{path.name}: Authenticode verification failed: {reason}")
        return "No verified Authenticode"
    if record["formato"] == "APK":
        if not record.get("certificados_sha256"):
            raise ReleaseError("Missing Android signing certificate fingerprint")
        return "Android release key" if record["assinatura"] == PASS else "No (Android debug key)"
    if record["formato"] == "DMG":
        return "Developer ID and notarization" if record["assinatura"] == PASS else "No verified Developer ID and notarization"
    return "N/A"


def publish(args: argparse.Namespace) -> int:
    identity, _ = read_profile()
    tag, sha = args.tag, os.environ["GITHUB_SHA"]
    if version_of(tag) != identity["version"] or tag_commit(tag) != sha:
        raise ReleaseError(f"{tag} must identify this run's commit {sha} and version {identity['version']}")
    release = find_release(tag)
    if release is None or release["draft"]:
        raise ReleaseError(f"The release for {tag} is missing; run prepare first")
    required = required_packages(identity["version"])
    authenticode = authenticode_records(args.authenticode)
    assets = release_assets(release)
    statuses, failed = {}, False
    reference = None
    for path in sorted(p for p in args.packages.rglob("*") if p.is_file() and not p.is_symlink()):
        name = canonical_name(path.name)
        if name not in required:
            print(f"::warning::{path.name} is not part of the distribution matrix and was not published")
            continue
        record = audit(path, identity)
        entry = {"sha256": record["sha256"], "run": run_url(), "commit": sha}
        try:
            if record["status"] != PASS:
                raise ReleaseError(f"Package inspection failed: {record.get('nota', record['status'])}")
            signature = production_signature(path, record, authenticode)
            if record["formato"] == "APK" and record["assinatura"] == PASS:
                certificates = set(record["certificados_sha256"])
                if reference is None:
                    reference = published_certificates(tag, release, assets, identity) or certificates
                if certificates != reference:
                    raise ReleaseError("Different production certificate than the other release APKs")
            published, note = upload(tag, release, path, name)
            entry.update(state=PUBLISHED, sha256=published)
            if note:
                entry["note"] = note
            else:
                entry["signature"] = signature
        except ReleaseError as error:
            entry.update(state="failed", reason=str(error))
            failed = True
        statuses[name] = entry
        level = "notice" if entry["state"] == PUBLISHED else "error"
        print(f"::{level}::{name}: {entry['state']}. {entry.get('reason') or entry.get('note') or ''}".rstrip())
    args.status.parent.mkdir(parents=True, exist_ok=True)
    args.status.write_text(json.dumps(statuses, indent=2, sort_keys=True) + "\n")
    try:
        refresh(tag, statuses, final=False)
    except ReleaseError as error:
        print(f"::warning::Release status not refreshed; the final step rewrites it: {error}")
    return 1 if failed else 0


def render(tag: str, version: str, entries: dict, assets: dict) -> str:
    required = sorted(required_packages(version))
    available = [name for name in required if entries[name]["state"] == PUBLISHED]
    pending = [name for name in required if entries[name]["state"] != PUBLISHED]
    lines = [BEGIN, "## Packages", "",
             f"**{len(available)} of {len(required)} packages published.** "
             + ("This pre-release is incomplete; the pending packages are added to it when they pass their checks."
                if pending else "Every package of the distribution matrix is published."),
             "", f"Tag `{tag}` · commit `{tag_commit(tag)}`. Check downloads against `{SUMS}`: "
             f"`sha256sum --check --ignore-missing {SUMS}`.", ""]
    if available:
        lines += ["### Available", "", "| Package | Platform | Production signature | SHA-256 | Build |",
                  "| --- | --- | --- | --- | --- |"]
        lines += [f"| [{name}]({assets[name]['browser_download_url']}) | {platform_of(name)} | "
                  f"{entries[name].get('signature', 'Unverified')} | "
                  f"`{entries[name]['sha256']}` | [run]({entries[name].get('run', '')}) |" for name in available]
        lines.append("")
    if pending:
        lines += ["### Pending", "", "| Package | Platform | Reason |", "| --- | --- | --- |"]
        for name in pending:
            entry = entries[name]
            reason = entry.get("reason", "Not built for this tag yet").replace("|", r"\|")
            if entry.get("run"):
                reason += f" ([run]({entry['run']}))"
            lines.append(f"| {name} | {platform_of(name)} | {reason} |")
        lines.append("")
    data = json.dumps({name: entries[name] for name in required}, sort_keys=True, separators=(",", ":"))
    lines += [f"<!-- foxxdesk-status-data {data} -->", END]
    return "\n".join(lines)


def refresh(tag: str, statuses: dict, final: bool) -> list[str]:
    """Rewrite SHA256SUMS, the status block and the prerelease flag. Returns the pending names."""
    version = version_of(tag)
    release = find_release(tag)
    if release is None:
        raise ReleaseError(f"No release for {tag}")
    assets = release_assets(release)
    body = release.get("body") or ""
    previous = json.loads(match[1]) if (match := DATA.search(body)) else {}
    entries = {}
    for name in required_packages(version):
        entry = dict(statuses.get(name) or previous.get(name) or {})
        asset = assets.get(name)
        if asset and asset.get("state") == "uploaded":
            digest = (asset.get("digest") or "").removeprefix("sha256:")
            if entry.get("sha256") != digest or "signature" not in entry:
                prior = previous.get(name, {})
                entry = dict(prior) if prior.get("sha256") == digest else {}
            entry.update(state=PUBLISHED, sha256=digest)
            entry.pop("reason", None)
        elif entry.get("state") in (None, PUBLISHED):
            entry = {"state": "missing", "run": run_url(),
                     "reason": "Not produced by this run (the build failed or was not selected)"
                     if final else "Not published yet; the build may still be running"}
        entries[name] = entry

    others = {name: asset for name, asset in assets.items() if name != SUMS}
    if final and others:
        manifest = checksum_manifest([list(others.values())])
        current = (assets.get(SUMS, {}).get("digest") or "").removeprefix("sha256:")
        if hashlib.sha256(manifest.encode()).hexdigest() != current:
            with tempfile.TemporaryDirectory() as directory:
                sums = Path(directory) / SUMS
                sums.write_text(manifest)
                gh("release", "upload", tag, str(sums), "--clobber", "--repo", repo())

    block = render(tag, version, entries, assets)
    if BEGIN in body and END in body:
        body = body[:body.index(BEGIN)] + block + body[body.index(END) + len(END):]
    else:
        body = f"{body.rstrip()}\n\n{block}\n".lstrip()
    pending = [name for name in sorted(entries) if entries[name]["state"] != PUBLISHED]
    patch = {"body": body}
    if pending:
        patch["prerelease"] = True
    gh("api", "--method", "PATCH", f"repos/{repo()}/releases/{release['id']}", "--input", "-", stdin=json.dumps(patch))
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as file:
            file.write(f"[{tag}]({release['html_url']})\n\n" + block.split("<!-- foxxdesk-status-data")[0] + "\n")
    return pending


def finalize(args: argparse.Namespace) -> None:
    if tag_commit(args.tag) != os.environ["GITHUB_SHA"]:
        raise ReleaseError("Release tag no longer identifies this build")
    statuses = {}
    for path in sorted(args.status_dir.rglob("*.json")) if args.status_dir.is_dir() else []:
        records = json.loads(path.read_text())
        if any(entry.get("commit") != os.environ["GITHUB_SHA"] for entry in records.values()):
            raise ReleaseError(f"{path.name}: publication records belong to a different commit")
        statuses.update(records)
    release = find_release(args.tag)
    if release is None:
        raise ReleaseError(f"No release for {args.tag}")
    for path in args.files:
        upload(args.tag, release, path, path.name)
    pending = refresh(args.tag, statuses, final=True)
    print(f"{len(required_packages(version_of(args.tag))) - len(pending)} published, {len(pending)} pending")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("prepare")
    command.add_argument("--tag", default="")
    command.add_argument("files", nargs="*", type=Path)
    command = commands.add_parser("publish")
    command.add_argument("--tag", required=True)
    command.add_argument("--packages", type=Path, required=True)
    command.add_argument("--status", type=Path, required=True)
    command.add_argument("--authenticode", type=Path)
    command = commands.add_parser("finalize")
    command.add_argument("--tag", required=True)
    command.add_argument("--status-dir", type=Path, required=True)
    command.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            prepare(args)
        elif args.command == "publish":
            return publish(args)
        else:
            finalize(args)
    except ReleaseError as error:
        print(f"::error::{error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
