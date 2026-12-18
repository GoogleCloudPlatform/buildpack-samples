"""Shared helper for reading enabled CI samples.

Requires Python 3.11+.
"""

import pathlib

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
ENABLED_SAMPLES_REL_PATH = pathlib.Path(".github", "enabled-samples.txt")


def load_enabled_samples(repo_root: pathlib.Path = REPO_ROOT) -> list[str]:
    """Loads and validates sample directory names from enabled-samples.txt.

    Strips `#` comments and blank lines, rejects duplicate entries, and ensures
    every entry is a direct child directory of `repo_root` (rejecting `.`,
    `..`, nested paths, and symlinks escaping `repo_root`).

    Args:
        repo_root: Root directory of the buildpack-samples repository.

    Returns:
        List of validated sample directory names in file order.

    Raises:
        FileNotFoundError: If `.github/enabled-samples.txt` does not exist.
        ValueError: If an entry is duplicated, not a direct child directory
            name, or does not exist under `repo_root`.
    """
    list_path = repo_root / ENABLED_SAMPLES_REL_PATH
    if not list_path.is_file():
        raise FileNotFoundError(f"Missing enabled samples list: {list_path}")

    resolved_root = repo_root.resolve()
    samples: list[str] = []
    seen: set[str] = set()
    lines = list_path.read_text(encoding="utf-8").splitlines()
    for line_num, raw_line in enumerate(lines, start=1):
        entry = raw_line.split("#", 1)[0].strip()
        if not entry:
            continue
        if (
            entry in {".", ".."}
            or "/" in entry
            or "\\" in entry
        ):
            raise ValueError(
                f"Invalid sample name {entry!r} at {list_path}:{line_num}; "
                "expected a top-level directory name"
            )
        if entry in seen:
            raise ValueError(
                f"Duplicate sample {entry!r} at {list_path}:{line_num}"
            )
        sample_dir = repo_root / entry
        if (
            not sample_dir.is_dir()
            or sample_dir.resolve().parent != resolved_root
        ):
            raise ValueError(
                f"Enabled sample {entry!r} at {list_path}:{line_num} "
                f"is not a direct child directory of {repo_root}"
            )
        seen.add(entry)
        samples.append(entry)
    return samples
