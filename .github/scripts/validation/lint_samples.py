#!/usr/bin/env python3
"""Static policy checks for enabled Google Cloud Buildpacks samples.

Requires Python 3.11+ (uses stdlib `tomllib`).
"""

import argparse
import pathlib
import re
import subprocess
import sys
import tomllib

import enabled_samples

EXPECTED_BUILDER = "gcr.io/buildpacks/builder:google-24"
EXPECTED_SCHEMA = "0.2"
DEPLOY_BUTTON_PREFIX = (
    "https://deploy.cloud.run"
    "?git_repo=https://github.com/GoogleCloudPlatform/buildpack-samples.git"
    "&dir="
)

FORBIDDEN_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"gcr\.io/buildpacks/builder"
            r"(?!:google-24(?![\w.-]))(?:[:/][\w.-]+)?",
            re.ASCII,
        ),
        "forbidden or unpinned builder reference "
        "(pin gcr.io/buildpacks/builder:google-24)",
    ),
    (
        re.compile(r"gcr\.io/\$\{?PROJECT_ID\}?", re.ASCII | re.IGNORECASE),
        "legacy Container Registry gcr.io/$PROJECT_ID reference",
    ),
    (
        re.compile(
            r"airlock-proxy|\.corp\.google\.com", re.ASCII | re.IGNORECASE
        ),
        "internal Google proxy or corp hostname",
    ),
)
BARE_DEPLOY_BUTTON_RE = re.compile(
    r"\]\(https://deploy\.cloud\.run/?\)", re.ASCII
)


def git_tracked_files(
    repo_root: pathlib.Path, sample: str
) -> list[pathlib.Path]:
    """Lists git-tracked files in a sample directory.

    Falls back to scanning files on disk when `sample` has not yet been staged
    in the git index.

    Args:
        repo_root: Root directory of the git repository.
        sample: Top-level sample directory name.

    Returns:
        List of file paths under `repo_root / sample`.

    Raises:
        subprocess.CalledProcessError: If `git ls-files` fails.
    """
    proc = subprocess.run(
        ["git", "ls-files", "-z", "--", sample],
        cwd=repo_root,
        stdout=subprocess.PIPE,
        check=True,
    )
    rel_paths = [
        raw_path.decode("utf-8")
        for raw_path in proc.stdout.split(b"\0")
        if raw_path
    ]
    if rel_paths:
        return [repo_root / rel_path for rel_path in rel_paths]
    return sorted(
        path for path in (repo_root / sample).rglob("*") if path.is_file()
    )


def check_project_toml(sample_dir: pathlib.Path, sample: str) -> list[str]:
    """Validates CNB `project.toml` schema 0.2, builder pinning, and build env.

    Guards all nested TOML lookups against unexpected scalar or non-table
    values so malformed files report policy errors rather than crashing.

    Args:
        sample_dir: Absolute path to the sample directory.
        sample: Top-level sample directory name used in error messages.

    Returns:
        List of policy error strings (empty when valid).
    """
    errors: list[str] = []
    project_toml = sample_dir / "project.toml"
    if not project_toml.is_file():
        return [f"{sample}: missing project.toml"]

    try:
        data = tomllib.loads(project_toml.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return [f"{sample}/project.toml: invalid TOML: {exc}"]

    meta = data.get("_")
    schema_version = (
        meta.get("schema-version") if isinstance(meta, dict) else None
    )
    if schema_version != EXPECTED_SCHEMA:
        errors.append(
            f"{sample}/project.toml: expected [_].schema-version = "
            f'"{EXPECTED_SCHEMA}", got {schema_version!r}'
        )
    if "build" in data:
        errors.append(
            f"{sample}/project.toml: "
            "legacy schema 0.1 [build] table is forbidden"
        )

    io_section = data.get("io")
    buildpacks_config = (
        io_section.get("buildpacks") if isinstance(io_section, dict) else None
    )
    if not isinstance(buildpacks_config, dict):
        errors.append(
            f"{sample}/project.toml: missing or invalid [io.buildpacks] table"
        )
        return errors

    builder = buildpacks_config.get("builder")
    if builder != EXPECTED_BUILDER:
        errors.append(
            f"{sample}/project.toml: expected [io.buildpacks].builder = "
            f'"{EXPECTED_BUILDER}", got {builder!r}'
        )

    build_config = buildpacks_config.get("build")
    if build_config is None:
        return errors
    if not isinstance(build_config, dict):
        errors.append(
            f"{sample}/project.toml: [io.buildpacks.build] must be a table"
        )
        return errors

    env_entries = build_config.get("env", [])
    if not isinstance(env_entries, list):
        errors.append(
            f"{sample}/project.toml: "
            "[[io.buildpacks.build.env]] must be an array of tables"
        )
        return errors

    for env_entry in env_entries:
        if not isinstance(env_entry, dict):
            errors.append(
                f"{sample}/project.toml: "
                "each [[io.buildpacks.build.env]] entry must be a table"
            )
            continue
        if (
            env_entry.get("name") == "NODE_ENV"
            and str(env_entry.get("value", "")).lower() == "development"
        ):
            errors.append(
                f"{sample}/project.toml: "
                'setting NODE_ENV="development" is forbidden'
            )

    return errors


def check_tracked_files(repo_root: pathlib.Path, sample: str) -> list[str]:
    """Checks tracked sample files for binary JARs and forbidden references.

    Skips missing files (for example, locally deleted index entries or broken
    symlinks) and non-UTF-8 binary files.

    Args:
        repo_root: Root directory of the git repository.
        sample: Top-level sample directory name.

    Returns:
        List of policy error strings (empty when valid).
    """
    errors: list[str] = []
    for file_path in git_tracked_files(repo_root, sample):
        rel = file_path.relative_to(repo_root).as_posix()
        if file_path.suffix.lower() == ".jar":
            errors.append(f"{rel}: committed .jar binary artifact is forbidden")
            continue
        if not file_path.is_file():
            continue
        try:
            text = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern, reason in FORBIDDEN_PATTERNS:
            if pattern.search(text):
                errors.append(f"{rel}: {reason}")
    return errors


def check_readme_links(
    sample_dir: pathlib.Path, sample: str, root_readme: str
) -> list[str]:
    """Checks parameterized Cloud Run deploy buttons and root README indexing.

    Args:
        sample_dir: Absolute path to the sample directory.
        sample: Top-level sample directory name.
        root_readme: Contents of the repository's root `README.md`.

    Returns:
        List of policy error strings (empty when valid).
    """
    errors: list[str] = []
    readme_path = sample_dir / "README.md"
    if not readme_path.is_file():
        errors.append(f"{sample}: missing README.md")
    else:
        readme_text = readme_path.read_text(encoding="utf-8")
        expected_button = f"{DEPLOY_BUTTON_PREFIX}{sample}"
        if expected_button not in readme_text:
            errors.append(
                f"{sample}/README.md: missing parameterized Cloud Run deploy "
                f"link ({expected_button})"
            )
        if BARE_DEPLOY_BUTTON_RE.search(readme_text):
            errors.append(
                f"{sample}/README.md: bare unparameterized "
                "https://deploy.cloud.run link is forbidden"
            )

    if f"[{sample}]({sample})" not in root_readme:
        errors.append(f"README.md: missing entry for [{sample}]({sample})")
    return errors


def lint_sample(
    repo_root: pathlib.Path, sample: str, root_readme: str
) -> list[str]:
    """Runs all static policy checks against a single sample directory.

    Args:
        repo_root: Root directory of the git repository.
        sample: Top-level sample directory name.
        root_readme: Contents of the repository's root `README.md`.

    Returns:
        Combined list of policy error strings across all checks.
    """
    sample_dir = repo_root / sample
    return [
        *check_project_toml(sample_dir, sample),
        *check_tracked_files(repo_root, sample),
        *check_readme_links(sample_dir, sample, root_readme),
    ]


def main() -> int:
    """CLI entrypoint running policy checks for enabled samples."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sample",
        action="append",
        help="Override enabled samples list for local testing",
    )
    args = parser.parse_args()

    try:
        enabled = (
            args.sample
            if args.sample
            else enabled_samples.load_enabled_samples(
                enabled_samples.REPO_ROOT
            )
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1

    root_readme = (enabled_samples.REPO_ROOT / "README.md").read_text(
        encoding="utf-8"
    )
    all_errors: list[str] = []
    for sample in enabled:
        all_errors.extend(
            lint_sample(enabled_samples.REPO_ROOT, sample, root_readme)
        )

    if all_errors:
        for err in all_errors:
            print(f"::error::{err}", file=sys.stderr)
        print(
            f"Policy lint failed with {len(all_errors)} error(s).",
            file=sys.stderr,
        )
        return 1

    print(
        f"Policy lint passed for {len(enabled)} enabled sample(s): "
        f"{', '.join(enabled)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
