#!/usr/bin/env python3
"""Select enabled samples to smoke test for the current GitHub Actions event.

Requires Python 3.11+.
"""

import argparse
from collections.abc import Collection
import json
import pathlib
import subprocess
import sys

import enabled_samples


def discover_samples(
    repo_root: pathlib.Path,
    enabled: Collection[str],
    *,
    event_name: str,
    base_sha: str,
) -> list[str]:
    """Determines which enabled samples should be smoke-tested.

    For non-`pull_request` events (or when `base_sha` is empty), returns all
    enabled samples. For pull requests, inspects changed paths via `git diff`
    (falling back from three-dot `base_sha...HEAD` to two-dot `base_sha HEAD`
    when merge-base history is unavailable). Changes under `.github/` or to the
    root `README.md` trigger all enabled samples; otherwise, only enabled
    samples with changed files are returned.

    Args:
        repo_root: Root directory of the git repository.
        enabled: Collection of enabled top-level sample directory names.
        event_name: GitHub Actions event name (for example, `pull_request`).
        base_sha: Pull request base commit SHA, or empty string.

    Returns:
        Sorted list of enabled sample names to build and smoke-test.

    Raises:
        subprocess.CalledProcessError: If both `git diff` invocations fail.
    """
    if event_name != "pull_request" or not base_sha:
        return sorted(enabled)

    three_dot_cmd = [
        "git",
        "diff",
        "--name-only",
        "--no-renames",
        "-z",
        f"{base_sha}...HEAD",
    ]
    proc = subprocess.run(
        three_dot_cmd,
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        two_dot_cmd = [
            "git",
            "diff",
            "--name-only",
            "--no-renames",
            "-z",
            base_sha,
            "HEAD",
        ]
        proc = subprocess.run(
            two_dot_cmd,
            cwd=repo_root,
            stdout=subprocess.PIPE,
            check=True,
        )

    changed_files = [
        raw_path.decode("utf-8")
        for raw_path in proc.stdout.split(b"\0")
        if raw_path
    ]
    if any(
        rel_path.startswith(".github/") or rel_path == "README.md"
        for rel_path in changed_files
    ):
        return sorted(enabled)

    enabled_set = set(enabled)
    changed_dirs = {
        pathlib.PurePosixPath(rel_path).parts[0] for rel_path in changed_files
    }
    return sorted(changed_dirs & enabled_set)


def main() -> int:
    """CLI entrypoint printing a JSON list of selected sample names."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--event", default="", help="GitHub Actions event name"
    )
    parser.add_argument(
        "--base-sha", default="", help="PR base commit SHA"
    )
    args = parser.parse_args()

    try:
        enabled = enabled_samples.load_enabled_samples(
            enabled_samples.REPO_ROOT
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1

    selected = discover_samples(
        enabled_samples.REPO_ROOT,
        enabled,
        event_name=args.event,
        base_sha=args.base_sha,
    )
    print(json.dumps(selected))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
