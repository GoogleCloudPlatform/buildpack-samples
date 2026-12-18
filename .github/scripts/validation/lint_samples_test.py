"""Unit tests for lint_samples."""

import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

import lint_samples

VALID_PROJECT_TOML = """\
[_]
schema-version = "0.2"

[io.buildpacks]
builder = "gcr.io/buildpacks/builder:google-24"
exclude = ["README.md", ".git"]

[[io.buildpacks.build.env]]
name = "GOOGLE_RUNTIME_VERSION"
value = "3.13"
"""


class LintSamplesTest(unittest.TestCase):
    """Tests for lint_samples checks."""

    def setUp(self) -> None:
        super().setUp()
        self._temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp_dir.cleanup)
        self.repo_root = pathlib.Path(self._temp_dir.name)
        self.sample_name = "sample-demo"
        self.sample_dir = self.repo_root / self.sample_name
        self.sample_dir.mkdir()
        self._write_valid_sample()

    def _write_valid_sample(self) -> None:
        (self.sample_dir / "project.toml").write_text(
            VALID_PROJECT_TOML, encoding="utf-8"
        )
        deploy_url = f"{lint_samples.DEPLOY_BUTTON_PREFIX}{self.sample_name}"
        (self.sample_dir / "README.md").write_text(
            f"# Demo\n\n"
            f"Builder: gcr.io/buildpacks/builder:google-24\n\n"
            f"[![Run](https://deploy.cloud.run/button.svg)]({deploy_url})\n",
            encoding="utf-8",
        )
        self.root_readme = f"| [{self.sample_name}]({self.sample_name}) |\n"

    @mock.patch.object(lint_samples, "git_tracked_files")
    def test_valid_sample_passes(self, mock_files: mock.MagicMock) -> None:
        mock_files.return_value = [
            self.sample_dir / "project.toml",
            self.sample_dir / "README.md",
        ]
        errors = lint_samples.lint_sample(
            self.repo_root, self.sample_name, self.root_readme
        )
        self.assertEqual(errors, [])

    def test_malformed_project_toml_types_return_errors_not_crash(self) -> None:
        cases = (
            ('_ = "0.2"\nio = "bad"\n', "missing or invalid [io.buildpacks]"),
            (
                '[_]\nschema-version = "0.2"\n'
                "[io.buildpacks]\n"
                'builder = "gcr.io/buildpacks/builder:google-24"\n'
                'build = "bad"\n',
                "[io.buildpacks.build] must be a table",
            ),
            (
                '[_]\nschema-version = "0.2"\n'
                "[io.buildpacks]\n"
                'builder = "gcr.io/buildpacks/builder:google-24"\n'
                "[io.buildpacks.build]\n"
                'env = "bad"\n',
                "must be an array of tables",
            ),
            (
                '[_]\nschema-version = "0.2"\n'
                "[io.buildpacks]\n"
                'builder = "gcr.io/buildpacks/builder:google-24"\n'
                "[io.buildpacks.build]\n"
                'env = ["not-a-table"]\n',
                "must be a table",
            ),
        )
        for toml_text, expected_msg in cases:
            with self.subTest(expected_msg=expected_msg):
                (self.sample_dir / "project.toml").write_text(
                    toml_text, encoding="utf-8"
                )
                errors = lint_samples.check_project_toml(
                    self.sample_dir, self.sample_name
                )
                self.assertTrue(
                    any(expected_msg in err for err in errors),
                    msg=f"Expected {expected_msg!r} in {errors}",
                )

    def test_rejects_node_env_development_and_legacy_build_table(self) -> None:
        (self.sample_dir / "project.toml").write_text(
            '[_]\nschema-version = "0.2"\n'
            "[build]\n"
            "[io.buildpacks]\n"
            'builder = "gcr.io/buildpacks/builder:google-24"\n'
            "[[io.buildpacks.build.env]]\n"
            'name = "NODE_ENV"\n'
            'value = "development"\n',
            encoding="utf-8",
        )
        errors = lint_samples.check_project_toml(
            self.sample_dir, self.sample_name
        )
        self.assertTrue(any("[build] table" in err for err in errors))
        self.assertTrue(any('NODE_ENV="development"' in err for err in errors))

    @mock.patch.object(lint_samples, "git_tracked_files")
    def test_flags_jar_forbidden_patterns_and_skips_missing_files(
        self, mock_files: mock.MagicMock
    ) -> None:
        bad_doc = self.sample_dir / "bad.md"
        bad_doc.write_text(
            "gcr.io/buildpacks/builder:v1\n"
            "gcr.io/buildpacks/builder\n"
            "gcr.io/buildpacks/builder:google-24-full\n"
            "gcr.io/$PROJECT_ID/app\n"
            "https://airlock-proxy.uplink.goog\n",
            encoding="utf-8",
        )
        jar_file = self.sample_dir / "gradle-wrapper.jar"
        jar_file.write_bytes(b"PK\x03\x04")
        missing_file = self.sample_dir / "deleted-locally.txt"

        mock_files.return_value = [bad_doc, jar_file, missing_file]
        errors = lint_samples.check_tracked_files(
            self.repo_root, self.sample_name
        )

        self.assertTrue(any(".jar" in err for err in errors))
        self.assertTrue(any("forbidden or unpinned" in err for err in errors))
        self.assertTrue(any("Container Registry" in err for err in errors))
        self.assertTrue(any("internal Google proxy" in err for err in errors))

    def test_readme_checks_bare_button_and_root_entry(self) -> None:
        (self.sample_dir / "README.md").write_text(
            "[![Run](https://deploy.cloud.run/button.svg)]"
            "(https://deploy.cloud.run)\n",
            encoding="utf-8",
        )
        errors = lint_samples.check_readme_links(
            self.sample_dir, self.sample_name, root_readme="# Empty\n"
        )
        self.assertEqual(len(errors), 3)

    @mock.patch.object(subprocess, "run")
    def test_git_tracked_files_uses_nul_delimiter(
        self, mock_run: mock.MagicMock
    ) -> None:
        mock_run.return_value = subprocess.CompletedProcess(
            args=["git"],
            returncode=0,
            stdout=b"sample-demo/README.md\0sample-demo/project.toml\0",
        )
        files = lint_samples.git_tracked_files(self.repo_root, self.sample_name)
        self.assertEqual(
            files,
            [
                self.repo_root / "sample-demo/README.md",
                self.repo_root / "sample-demo/project.toml",
            ],
        )


if __name__ == "__main__":
    unittest.main()
