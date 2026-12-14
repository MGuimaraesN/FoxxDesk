"""Validate product identity and apply a reviewed FoxxDesk version to upstream source."""
from __future__ import annotations

import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
SUBMODULE = Path("libs/hbb_common")


def read_profile(root: Path = ROOT):
    with (root / "foxxdesk.toml").open("rb") as file:
        manifest = tomllib.load(file)
    identity = manifest["identity"]
    return identity, manifest["upstream"][identity["version"]]


def source_errors(root: Path, identity: dict) -> list[str]:
    version = identity["version"]
    name = identity["name"]
    slug = identity["slug"]
    android = identity["android_id"]
    apple = identity["apple_id"]
    homepage = identity["website"]
    required = {
        "Cargo.toml": [f'name = "{slug}"', f'version = "{version}"', 'license = "AGPL-3.0-only"'],
        "flutter/pubspec.yaml": [f"version: {version}+{identity['android_build']}"],
        "flutter/android/app/build.gradle": [f'namespace "{android}"', f'applicationId "{android}"'],
        "flutter/android/app/src/main/AndroidManifest.xml": [f'package="{android}"', f'android:label="{name}"'],
        "flutter/macos/Runner/Configs/AppInfo.xcconfig": [f"PRODUCT_NAME = {name}", f"PRODUCT_BUNDLE_IDENTIFIER = {apple}"],
        "flutter/ios/Runner.xcodeproj/project.pbxproj": [f"PRODUCT_BUNDLE_IDENTIFIER = {apple};"],
        "flutter/windows/runner/Runner.rc": [f'"ProductName", "{name}"', f'"CompanyName", "{identity["developer"]}"'],
        f"res/{slug}.desktop": [f"Name={name}", f"Exec={slug}"],
        "build.py": [f"Homepage: {homepage}"],
        ".github/workflows/flutter-build.yml": [f'VERSION: "{version}"'],
    }
    errors = []
    for path, values in required.items():
        file = root / path
        if not file.is_file():
            errors.append(f"{path}: missing")
            continue
        text = file.read_text(encoding="utf-8")
        for value in values:
            if value not in text:
                errors.append(f"{path}: missing {value}")
        if "mgnsystems.xyz" in text:
            errors.append(f"{path}: previous FoxxDesk website")
    plist = root / "flutter/ios/Runner/Info.plist"
    if not plist.is_file() or plistlib.loads(plist.read_bytes())["CFBundleDisplayName"] != name:
        errors.append("iOS Info.plist: unexpected display name")
    translations = sorted((root / "src/lang").glob("*.rs"))
    if not translations:
        errors.append("src/lang: missing translation tables")
    for path in translations:
        if path.stem == "template":
            continue
        text = path.read_text(encoding="utf-8")
        values = re.findall(r'^\s*\("powered_by_me", "([^"]*)"\)', text, re.M)
        if len(values) != 1 or name not in values[0] or "rustdesk" in values[0].lower():
            errors.append(f"{path.relative_to(root)}: unexpected institutional translation")
    return errors


def git(root: Path, *args: str, data: bytes | None = None, capture=True) -> bytes:
    env = os.environ.copy()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(key, None)
    env["GIT_CEILING_DIRECTORIES"] = str(root.parent)
    return subprocess.run(
        ["git", "-C", str(root), *args], input=data,
        stdout=subprocess.PIPE if capture else None, env=env, check=True,
    ).stdout


def clean_submodule_revision(target: Path) -> str | None:
    submodule = target / SUBMODULE
    if submodule.is_symlink() or submodule.parent.is_symlink():
        raise ValueError(f"{SUBMODULE} must not be a symlink")
    if not submodule.exists() or not any(submodule.iterdir()):
        return None
    if not (submodule / ".git").exists():
        raise ValueError(f"{SUBMODULE} must be empty or an initialized Git submodule")
    if git(submodule, "status", "--porcelain"):
        raise ValueError(f"{SUBMODULE} has local changes")
    return git(submodule, "rev-parse", "HEAD").decode().strip()


def apply_reviewed_version(target: Path, apply: bool, source_revision: str | None = None) -> int:
    identity, profile = read_profile()
    with (target / "Cargo.toml").open("rb") as file:
        package = tomllib.load(file)["package"]
    version = identity["version"]
    if package["version"] != version:
        raise ValueError(f"Expected source for {version}, found {package['version']}")
    if package["name"] == identity["slug"]:
        errors = source_errors(target, identity)
        if errors:
            raise ValueError("\n".join(errors))
        print(f"FoxxDesk {version}: identity verified; 0 changes")
        return 0
    if package["name"] != "rustdesk":
        raise ValueError("Expected RustDesk source or an existing FoxxDesk checkout")

    manifest = tomllib.loads((ROOT / "foxxdesk.toml").read_text(encoding="utf-8"))
    source_commit = source_revision or manifest["rebrand"]["reviewed_commit"]
    if not re.fullmatch(r"[a-f0-9]{40}", source_commit):
        raise ValueError("Use the full lowercase Git commit SHA of the reviewed FoxxDesk source")
    source_identity = tomllib.loads(git(ROOT, "show", f"{source_commit}:foxxdesk.toml").decode())
    if source_identity["identity"] != identity or source_identity["upstream"][version] != profile:
        raise ValueError("The identity profile must match the committed FoxxDesk source")
    fork_revision = profile["foxxdesk_hbb_common"]
    if git(ROOT, "rev-parse", f"{source_commit}:{SUBMODULE}").decode().strip() != fork_revision:
        raise ValueError("The FoxxDesk source commit has a different hbb_common gitlink")
    original_revision = clean_submodule_revision(target)
    if original_revision not in (None, profile["hbb_common"], fork_revision):
        raise ValueError(f"{SUBMODULE} is not at the expected upstream or FoxxDesk revision")

    with tempfile.TemporaryDirectory(prefix="foxxdesk-rebrand-") as directory:
        repo = Path(directory)
        git(repo, "init", "--bare", "-q")
        git(repo, "fetch", "--no-tags", "--depth=1", str(ROOT), source_commit)
        git(repo, "fetch", "--no-tags", "--depth=1", profile["client_repository"], f"refs/tags/{version}")
        if git(repo, "rev-parse", "FETCH_HEAD").decode().strip() != profile["commit"]:
            raise ValueError("The official RustDesk tag differs from the identity profile")
        references = (profile["commit"], source_commit, "--", ".", f":(exclude){SUBMODULE}")
        patch = git(repo, "diff", "--binary", "--no-ext-diff", *references)
        if not patch:
            raise ValueError("The reviewed FoxxDesk changes are missing")
        git(target, "apply", "--check", data=patch)
        print(f"Reviewed FoxxDesk source: {source_commit}")
        print(git(repo, "diff", "--name-status", *references).decode(), end="")
        print(f"hbb_common: {original_revision or 'missing'} -> {fork_revision}")
        if not apply:
            print("Dry-run: verified patch applies without writing project files")
            return 0

        fork = repo / "hbb-source"
        fork.mkdir()
        git(fork, "init", "-q")
        git(fork, "fetch", "--no-tags", "--depth=1", profile["foxxdesk_hbb_common_repository"], fork_revision)
        git(fork, "checkout", "--detach", fork_revision)
        git(target, "apply", data=patch)
        submodule = target / SUBMODULE
        try:
            if original_revision is None:
                shutil.copytree(fork, submodule, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
            elif original_revision != fork_revision:
                git(submodule, "fetch", "--no-tags", str(fork), fork_revision)
                git(submodule, "checkout", "--detach", fork_revision)
        except (OSError, subprocess.CalledProcessError):
            git(target, "apply", "--reverse", data=patch)
            raise
    errors = source_errors(target, identity)
    if errors:
        raise ValueError("\n".join(errors))
    print(f"FoxxDesk {version} applied from {source_commit}")
    return 0
