"""Explicit source migrations and residual files handled by the rebrand transaction."""
from __future__ import annotations

from difflib import SequenceMatcher
from importlib.util import MAGIC_NUMBER
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

from foxxdesk_android_check import CLASSES, OLD_PACKAGE, PACKAGE, validate_source
from foxxdesk_identity import CONFLICT, git, product_changes

TEMPLATE = ".github/ISSUE_TEMPLATE/bug_report.yml"
METAINFO = "flatpak/com.foxxdesk.client.metainfo.xml"
RENAMES = {
    "res/rustdesk.desktop": "res/foxxdesk.desktop",
    "res/rustdesk-link.desktop": "res/foxxdesk-link.desktop",
    "res/rustdesk.service": "res/foxxdesk.service",
    "flatpak/rustdesk.json": "flatpak/foxxdesk.json",
    "flatpak/com.rustdesk.RustDesk.metainfo.xml": METAINFO,
    "res/msi/Package/Components/RustDesk.wxs": "res/msi/Package/Components/FoxxDesk.wxs",
    ".github/ISSUE_TEMPLATE/bug_report.yaml": TEMPLATE,
    **{(OLD_PACKAGE / f"{name}.kt").as_posix(): (PACKAGE / f"{name}.kt").as_posix() for name in CLASSES},
}

# These two fork-specific documents intentionally have different sections.
DOCUMENT_PAIRS = {
    TEMPLATE: ("19a7c51fb14c63dd37c2f5298e3e88e55b9908063ee45d8a39424a18f98b6c56",
               "557fd32c98f4efc3ff53b891d59e9dae087347ee6aba2ebf458877bb8bc54d18"),
    METAINFO: ("2b7410376c678429ed456303dab2ce895bd3c52d5eec0cf386e5518581f9a831",
               "66d31f0af322c0430124ef33b3f773a94d6ec1dff45c89ee5131a16a8e6cfe36"),
}
OLD_TOOLS = {"foxxdesk_ci_builder", "foxxdesk_ci_hotfix", "foxxdesk_gradle_retry",
             "foxxdesk_maven_fallback", "test_foxxdesk_gradle_retry", "test_foxxdesk_smart_ci"}
BACKUPS = ".rebrand_backup"


def safe_path(root, relative):
    path = Path(relative)
    if (path.anchor or ".." in path.parts or not path.parts or ".git" in path.parts
            or (path.parts[0] == BACKUPS and path != Path(BACKUPS))):
        raise ValueError(f"{relative}: invalid project path")
    file = root
    for part in path.parts:
        file /= part
        if file.is_symlink():
            raise ValueError(f"{relative}: symbolic link at {file}")
    return file


def fingerprint(path):
    if not path.exists():
        return None
    stat = path.stat()
    return stat.st_mode, stat.st_mtime_ns, hashlib.sha256(path.read_bytes()).digest()


def merge_lines(path, base, local, incoming):
    # Only combine disjoint edits to a known common source. Never choose a side on overlap.
    original = base.splitlines(True)
    edits = []
    for version in (local, incoming):
        lines = version.splitlines(True)
        for op, i, j, a, b in SequenceMatcher(None, original, lines, autojunk=False).get_opcodes():
            if op == "equal" or (i, j, lines[a:b]) in edits:
                continue
            if any(i == start or (i < end and j > start) for start, end, _ in edits):
                raise ValueError(f"{path}: conflicting duplicate near line {i + 1}")
            edits.append((i, j, lines[a:b]))
    for i, j, replacement in sorted(edits, reverse=True):
        original[i:j] = replacement
    return b"".join(original)


def validate_destination(path, data):
    text = data.decode("utf-8")
    if CONFLICT.search(text):
        raise ValueError(f"{path}: unresolved merge markers")
    if path.endswith((".desktop", ".service")):
        for field in ("Name", "Exec", "Icon") if path.endswith(".desktop") else ("ExecStart", "ExecStop"):
            primary = text.split("[Desktop Action", 1)[0]
            if len(re.findall(rf"^{field}=", primary, re.M)) != 1:
                raise ValueError(f"{path}: missing or duplicate {field}")
    elif path.endswith(".kt"):
        validate_source(Path(path), text)
    elif path.endswith(".json"):
        manifest = json.loads(text)
        if not isinstance(manifest, dict) or manifest.get("id") != "com.foxxdesk.client":
            raise ValueError(f"{path}: unexpected Flatpak ID")
    elif path.endswith((".xml", ".wxs")):
        try:
            doc = ET.fromstring(text)
            if path.endswith(".wxs") and not doc.tag.endswith("}Wix"):
                raise ValueError(f"{path}: expected a WiX component")
            if path == METAINFO and doc.findtext("id") != "com.foxxdesk.client":
                raise ValueError(f"{path}: incorrect Flatpak component ID")
        except ET.ParseError as exc:
            raise ValueError(f"{path}: {exc}") from exc
    elif path == TEMPLATE and ("FoxxDesk" not in text or "body:" not in text):
        raise ValueError(f"{path}: unknown issue template")


def issue_template(data):
    return data.replace(b"RustDesk Version(s)", b"FoxxDesk Version(s)").replace(
        b"What RustDesk version(s)", b"What FoxxDesk version(s)")


def migrated_sources(root, identity, plan):
    incoming = {}
    for old, new in RENAMES.items():
        src, dst = safe_path(root, old), safe_path(root, new)
        if not src.exists():
            continue
        if not src.is_file() or (dst.exists() and not dst.is_file()):
            raise ValueError(f"{old} -> {new}: expected regular files")
        incoming[new] = src.read_bytes()
        if dst.exists():
            plan.removals[old] = f"duplicate of {new}"
        else:
            plan.renames[new] = old
    missing = {new: incoming[new] for new in plan.renames}
    if TEMPLATE in missing:
        missing[TEMPLATE] = issue_template(missing[TEMPLATE])
    changes = product_changes(root, identity, missing)
    for new in RENAMES.values():
        file = root / new
        if new not in incoming and (new in changes or file.is_file()):
            validate_destination(new, changes[new] if new in changes else file.read_bytes())
    if not incoming:
        return changes
    converted = product_changes(root, identity, incoming) if plan.removals else changes
    for old, new in RENAMES.items():
        if new not in incoming:
            continue
        if new in missing:
            validate_destination(new, changes[new])
            continue
        current = (root / new).read_bytes()
        plan.originals[new] = fingerprint(root / new)
        local = changes.get(new, current)
        other = converted[new]
        pair = DOCUMENT_PAIRS.get(new)
        if pair and tuple(hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
                          for data in (other, local)) == pair:
            validate_destination(new, local)
            continue
        if new == TEMPLATE:
            other = issue_template(other)
        if other.replace(b"\r\n", b"\n") != local.replace(b"\r\n", b"\n"):
            try:
                base = git(root, "show", f"refs/tags/{identity['version']}:{old}")
            except subprocess.CalledProcessError as exc:
                raise ValueError(f"{old} -> {new}: conflicting copies without a common base") from exc
            if new == TEMPLATE:
                base = issue_template(base)
            base = product_changes(root, identity, missing | {new: base})[new]
            newline = b"\r\n" if b"\r\n" in local else b"\n"
            merged = merge_lines(new, *(data.replace(b"\r\n", b"\n") for data in (base, local, other)))
            local = merged.replace(b"\n", newline)
            if local != current:
                changes[new] = local
        validate_destination(new, local)
    return changes


def residuals(root, plan, tracked):
    directories = [OLD_PACKAGE, OLD_PACKAGE.parent, Path("overlay"), Path("patches")]
    for parent in ("scripts", "res/update"):
        cache = Path(parent) / "__pycache__"
        directories.append(cache)
        for p in sorted(safe_path(root, cache).glob("*.pyc")):
            match = re.fullmatch(r"(\w+)\.cpython-\d+(?:\.opt-\d+)?\.pyc", p.name)
            rel = p.relative_to(root).as_posix()
            if not match or rel in tracked or p.is_symlink() or not p.is_file():
                continue
            if f"{parent}/{match[1]}.py" not in tracked and match[1] not in OLD_TOOLS:
                continue
            with p.open("rb") as file:
                header = file.read(16)
            if len(header) == 16 and header[:4] in (MAGIC_NUMBER, b"\xcb\r\r\n", b"+\x0e\r\n"):
                plan.removals[rel] = "generated Python bytecode"

    for number in range(1, 9):
        group = "phoneScreenshots" if number <= 4 else "sevenInchScreenshots"
        name = f"{group}/{number}.png"
        old = f"fastlane/metadata/android/en-US/images/{name}"
        new = f"docs/upstream/rustdesk-android/{name}"
        src, dst = safe_path(root, old), safe_path(root, new)
        if src.is_file() and new in tracked and dst.is_file() and src.read_bytes() == dst.read_bytes():
            plan.originals[new] = fingerprint(dst)
            plan.removals[old] = f"identical archived image {new}"
            directories.append(Path(old).parent)

    gone = set(plan.removals) | set(plan.renames.values())
    for rel in sorted(set(directories), key=lambda p: (-len(p.parts), str(p))):
        folder = safe_path(root, rel)
        if folder.is_dir() and all(p.relative_to(root).as_posix() in gone for p in folder.iterdir()):
            plan.directories.append(rel.as_posix())
            gone.add(rel.as_posix())


def check_references(root, plan, tracked):
    removed = set(plan.removals) | set(plan.renames.values())
    if not removed and not plan.directories:
        return
    needles = {}
    for old in removed:
        if old.endswith(".kt"):
            needles[OLD_PACKAGE.as_posix()] = old
            needles["com.carriez.flutter_hbb." + Path(old).stem] = old
            needles["com/carriez/flutter_hbb/"] = old
        elif old.startswith("res/FoxxDesk") or old == "res/foxxdesk-banner.svg":
            needles[old] = old
        elif old.endswith(".png"):
            needles["/".join(old.split("/")[-2:])] = old
        elif old.endswith(".pyc"):
            needles[Path(old).name] = old
        elif old == "flatpak/rustdesk.json":
            needles["flatpak/rustdesk.json"] = old
            needles["rustdesk.json"] = old
        else:
            needles[Path(old).name] = old
    others = git(root, "ls-files", "--others", "--exclude-standard", "-z").decode().split("\0")
    for path in sorted((tracked | set(others) | set(plan)) - removed):
        if not path or path.startswith(BACKUPS + "/") or path in {
            "scripts/foxxdesk_cleanup.py", "scripts/foxxdesk_android_check.py",
            "scripts/apply_foxxdesk_icon.py", "scripts/apply_foxxdesk_rebrand.py",
            "scripts/test_foxxdesk_rebrand.py", "scripts/test_foxxdesk_android.py", "docs/REBRANDING.md",
        }:
            continue
        file = root / path
        if path not in plan and (file.is_symlink() or not file.is_file()):
            continue
        data = plan[path] if path in plan else safe_path(root, path).read_bytes()
        if b"\0" in data:
            continue
        text = data.decode("utf-8", errors="replace").replace("\\", "/")
        if path in {"scripts/foxxdesk_packages.patch", "scripts/foxxdesk_workflow.patch"}:
            text = "\n".join(line[1:] for line in text.splitlines() if line.startswith("+"))
        if path.startswith(".github/workflows/") or path in {"scripts/foxxdesk_packages.patch", "scripts/foxxdesk_workflow.patch"}:
            text = text.replace("fileName: rustdesk.json", "").replace("${{ github.workspace }}/rustdesk.json", "")
        for token, old in needles.items():
            if token in text and any(token in line and not line.lstrip().startswith(("#", "//"))
                                     for line in text.splitlines()):
                raise ValueError(f"{path}: unresolved reference to {old}")
