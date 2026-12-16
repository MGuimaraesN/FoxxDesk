#!/usr/bin/env python3
"""Collect aggregate FoxxDesk adoption snapshots through the official GitHub API."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess

from foxxdesk_identity import read_profile


def api(repo: str, suffix: str, *, paginated: bool = False, optional: bool = False):
    command = ["gh", "api", f"repos/{repo}{suffix}"]
    if paginated:
        command.extend(("--paginate", "--slurp"))
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if optional and result.returncode:
        print(f"GitHub traffic endpoint unavailable: {suffix}")
        return None
    result.check_returncode()
    content = json.loads(result.stdout)
    return [item for page in content for item in page] if paginated else content


def growth(path: Path, today: date, totals: dict) -> dict:
    history = sorted(path.glob("20??-??-??.json"), reverse=True)
    result = {}
    for days in (7, 30):
        cutoff = today - timedelta(days=days)
        baseline = next((snapshot for snapshot in history if date.fromisoformat(snapshot.stem) <= cutoff), None)
        if baseline is None:
            result[f"growth_{days}d"] = None
            continue
        reference = json.loads(baseline.read_text())
        delta = {key: value - reference["totals"][key] for key, value in totals.items()}
        result[f"growth_{days}d"] = {"from": baseline.stem, "to": today.isoformat(), "delta": delta}
    return result


def collect(path: Path) -> Path:
    identity, _ = read_profile()
    repo = identity["repository"].removeprefix("https://github.com/")
    today = datetime.now(timezone.utc).date()
    info = api(repo, "")
    releases = api(repo, "/releases", paginated=True)
    pulls = api(repo, "/pulls?state=all&per_page=100", paginated=True)
    issues = api(repo, "/issues?state=all&per_page=100", paginated=True)
    contributors = api(repo, "/contributors?per_page=100", paginated=True)
    published = [entry for entry in releases if not entry["draft"]]
    installable_suffixes = (".exe", ".msi", ".dmg", ".deb", ".rpm", ".apk", ".appimage", ".flatpak", ".pkg.tar.zst")
    totals = {
        "stars": info["stargazers_count"],
        "forks": info["forks_count"],
        "installer_downloads": sum(
            asset["download_count"] for release in published for asset in release["assets"]
            if asset["name"].lower().endswith(installable_suffixes)
        ),
        "github_contributors": len(contributors),
        "external_pull_requests": sum(
            pull["user"] is not None and pull["user"]["type"] == "User"
            and pull["author_association"] not in {"OWNER", "MEMBER", "COLLABORATOR"} for pull in pulls
        ),
        "issues": sum("pull_request" not in issue for issue in issues),
    }
    snapshot = {"date": today.isoformat(), "repository": repo, "totals": totals}
    for kind in ("views", "clones"):
        traffic = api(repo, f"/traffic/{kind}", optional=True)
        snapshot[f"traffic_{kind}_14d"] = (
            {"count": traffic["count"], "uniques": traffic["uniques"]} if traffic else None
        )
    snapshot.update(growth(path, today, totals))
    path.mkdir(parents=True, exist_ok=True)
    file = path / f"{today.isoformat()}.json"
    file.write_text(json.dumps(snapshot, indent=2) + "\n")
    return file


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    print(collect(parser.parse_args().output_dir))
