"""Shared helper for reading enabled CI samples."""

from __future__ import annotations

import pathlib

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
ENABLED_SAMPLES_PATH = REPO_ROOT / ".github" / "enabled-samples.txt"


def load_enabled_samples(repo_root: pathlib.Path = REPO_ROOT) -> list[str]:
    list_path = repo_root / ".github" / "enabled-samples.txt"
    if not list_path.is_file():
        raise SystemExit(f"error: missing {list_path}")

    samples: list[str] = []
    seen: set[str] = set()
    for lineno, raw in enumerate(list_path.read_text(encoding="utf-8").splitlines(), 1):
        entry = raw.split("#", 1)[0].strip()
        if not entry:
            continue
        if entry in seen:
            raise SystemExit(f"error: duplicate sample '{entry}' at {list_path}:{lineno}")
        if not (repo_root / entry).is_dir():
            raise SystemExit(
                f"error: enabled sample '{entry}' at {list_path}:{lineno} does not exist"
            )
        seen.add(entry)
        samples.append(entry)
    return samples
