#!/usr/bin/env python3
"""Select enabled samples to smoke test for the current GitHub Actions event."""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess

from enabled_samples import REPO_ROOT, load_enabled_samples


def discover_samples(
    repo_root: pathlib.Path,
    enabled: list[str],
    event_name: str,
    base_sha: str,
) -> list[str]:
    if event_name != "pull_request" or not base_sha:
        return sorted(enabled)

    proc = subprocess.run(
        ["git", "diff", "--name-only", f"{base_sha}...HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        proc = subprocess.run(
            ["git", "diff", "--name-only", base_sha, "HEAD"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
        )

    changed_files = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    if any(p.startswith(".github/") or p == "README.md" for p in changed_files):
        return sorted(enabled)

    enabled_set = set(enabled)
    changed_dirs = {pathlib.PurePosixPath(p).parts[0] for p in changed_files}
    return sorted(changed_dirs & enabled_set)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", default="", help="GitHub Actions event name")
    parser.add_argument("--base-sha", default="", help="PR base commit SHA")
    args = parser.parse_args()

    enabled = load_enabled_samples(REPO_ROOT)
    selected = discover_samples(REPO_ROOT, enabled, args.event, args.base_sha)
    print(json.dumps(selected))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
