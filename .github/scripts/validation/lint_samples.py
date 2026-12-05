#!/usr/bin/env python3
"""Static policy checks for enabled Google Cloud Buildpacks samples."""

from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys
import tomllib

from enabled_samples import REPO_ROOT, load_enabled_samples

EXPECTED_BUILDER = "gcr.io/buildpacks/builder:google-24"
EXPECTED_SCHEMA = "0.2"
DEPLOY_BUTTON_PREFIX = (
    "https://deploy.cloud.run"
    "?git_repo=https://github.com/GoogleCloudPlatform/buildpack-samples.git&dir="
)

FORBIDDEN_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(
            r"gcr\.io/buildpacks/builder(?!:google-24(?![\w.-]))(?:[:/][\w.-]+)?"
        ),
        "forbidden or unpinned builder reference (pin gcr.io/buildpacks/builder:google-24)",
    ),
    (
        re.compile(r"gcr\.io/\$\{?PROJECT_ID\}?", re.IGNORECASE),
        "legacy Container Registry gcr.io/$PROJECT_ID reference",
    ),
    (
        re.compile(r"airlock-proxy|\.corp\.google\.com", re.IGNORECASE),
        "internal Google proxy or corp hostname",
    ),
]
BARE_DEPLOY_BUTTON_RE = re.compile(r"\]\(https://deploy\.cloud\.run/?\)")


def git_tracked_files(repo_root: pathlib.Path, sample: str) -> list[pathlib.Path]:
    proc = subprocess.run(
        ["git", "ls-files", "-z", "--", sample],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )
    rel_paths = [p.decode("utf-8") for p in proc.stdout.split(b"\0") if p]
    if rel_paths:
        return [repo_root / p for p in rel_paths]
    return sorted(p for p in (repo_root / sample).rglob("*") if p.is_file())


def check_project_toml(sample_dir: pathlib.Path, sample: str) -> list[str]:
    errors: list[str] = []
    project_toml = sample_dir / "project.toml"
    if not project_toml.is_file():
        return [f"{sample}: missing project.toml"]

    try:
        data = tomllib.loads(project_toml.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return [f"{sample}/project.toml: invalid TOML: {exc}"]

    schema_version = data.get("_", {}).get("schema-version")
    if schema_version != EXPECTED_SCHEMA:
        errors.append(
            f"{sample}/project.toml: expected [_].schema-version = "
            f'"{EXPECTED_SCHEMA}", got {schema_version!r}'
        )
    if "build" in data:
        errors.append(
            f"{sample}/project.toml: legacy schema 0.1 [build] table is forbidden"
        )

    bp = data.get("io", {}).get("buildpacks", {})
    builder = bp.get("builder")
    if builder != EXPECTED_BUILDER:
        errors.append(
            f"{sample}/project.toml: expected [io.buildpacks].builder = "
            f'"{EXPECTED_BUILDER}", got {builder!r}'
        )

    for env_entry in bp.get("build", {}).get("env", []):
        if (
            env_entry.get("name") == "NODE_ENV"
            and str(env_entry.get("value", "")).lower() == "development"
        ):
            errors.append(
                f'{sample}/project.toml: setting NODE_ENV="development" is forbidden'
            )

    return errors


def check_tracked_files(repo_root: pathlib.Path, sample: str) -> list[str]:
    errors: list[str] = []
    for file_path in git_tracked_files(repo_root, sample):
        rel = file_path.relative_to(repo_root).as_posix()
        if file_path.suffix.lower() == ".jar":
            errors.append(f"{rel}: committed .jar binary artifact is forbidden")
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
    errors: list[str] = []
    readme_path = sample_dir / "README.md"
    if not readme_path.is_file():
        errors.append(f"{sample}: missing README.md")
    else:
        readme_text = readme_path.read_text(encoding="utf-8")
        expected_button = f"{DEPLOY_BUTTON_PREFIX}{sample}"
        if expected_button not in readme_text:
            errors.append(
                f"{sample}/README.md: missing parameterized Cloud Run deploy link ({expected_button})"
            )
        if BARE_DEPLOY_BUTTON_RE.search(readme_text):
            errors.append(
                f"{sample}/README.md: bare unparameterized https://deploy.cloud.run link is forbidden"
            )

    if f"[{sample}]({sample})" not in root_readme:
        errors.append(f"README.md: missing entry for [{sample}]({sample})")
    return errors


def lint_sample(repo_root: pathlib.Path, sample: str, root_readme: str) -> list[str]:
    sample_dir = repo_root / sample
    return [
        *check_project_toml(sample_dir, sample),
        *check_tracked_files(repo_root, sample),
        *check_readme_links(sample_dir, sample, root_readme),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sample",
        action="append",
        help="Override enabled samples list for local testing",
    )
    args = parser.parse_args()

    enabled = args.sample if args.sample else load_enabled_samples(REPO_ROOT)
    root_readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

    all_errors: list[str] = []
    for sample in enabled:
        all_errors.extend(lint_sample(REPO_ROOT, sample, root_readme))

    if all_errors:
        for err in all_errors:
            print(f"::error::{err}", file=sys.stderr)
        print(f"Policy lint failed with {len(all_errors)} error(s).", file=sys.stderr)
        return 1

    print(f"Policy lint passed for {len(enabled)} enabled sample(s): {', '.join(enabled)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
