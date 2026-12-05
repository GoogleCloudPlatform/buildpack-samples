"""Unit tests for discover_samples."""

import pathlib
import subprocess
import unittest
from unittest import mock

import discover_samples


class DiscoverSamplesTest(unittest.TestCase):
    """Tests for discover_samples.discover_samples."""

    def setUp(self) -> None:
        super().setUp()
        self.repo_root = pathlib.Path("/tmp/fake-repo")
        self.enabled = ["sample-python", "sample-go", "sample-dotnet"]

    def test_non_pr_event_returns_all_sorted(self) -> None:
        result = discover_samples.discover_samples(
            self.repo_root,
            self.enabled,
            event_name="push",
            base_sha="abc123",
        )
        self.assertEqual(
            result, ["sample-dotnet", "sample-go", "sample-python"]
        )

    def test_pr_without_base_sha_returns_all_sorted(self) -> None:
        result = discover_samples.discover_samples(
            self.repo_root,
            self.enabled,
            event_name="pull_request",
            base_sha="",
        )
        self.assertEqual(
            result, ["sample-dotnet", "sample-go", "sample-python"]
        )

    @mock.patch.object(subprocess, "run")
    def test_pr_filters_to_changed_enabled_samples(
        self, mock_run: mock.MagicMock
    ) -> None:
        mock_run.return_value = subprocess.CompletedProcess(
            args=["git"],
            returncode=0,
            stdout=b"sample-python/main.py\0sample-disabled/app.js\0",
        )

        result = discover_samples.discover_samples(
            self.repo_root,
            self.enabled,
            event_name="pull_request",
            base_sha="deadbeef",
        )

        self.assertEqual(result, ["sample-python"])
        mock_run.assert_called_once_with(
            [
                "git",
                "diff",
                "--name-only",
                "--no-renames",
                "-z",
                "deadbeef...HEAD",
            ],
            cwd=self.repo_root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    @mock.patch.object(subprocess, "run")
    def test_github_or_root_readme_change_triggers_all_enabled(
        self, mock_run: mock.MagicMock
    ) -> None:
        for changed in (b".github/workflows/ci.yml\0", b"README.md\0"):
            with self.subTest(changed=changed):
                mock_run.return_value = subprocess.CompletedProcess(
                    args=["git"], returncode=0, stdout=changed
                )
                result = discover_samples.discover_samples(
                    self.repo_root,
                    self.enabled,
                    event_name="pull_request",
                    base_sha="deadbeef",
                )
                self.assertEqual(
                    result, ["sample-dotnet", "sample-go", "sample-python"]
                )

    @mock.patch.object(subprocess, "run")
    def test_falls_back_to_two_dot_diff_when_three_dot_fails(
        self, mock_run: mock.MagicMock
    ) -> None:
        mock_run.side_effect = [
            subprocess.CompletedProcess(
                args=["git"], returncode=128, stdout=b"", stderr=b"no merge"
            ),
            subprocess.CompletedProcess(
                args=["git"], returncode=0, stdout=b"sample-go/main.go\0"
            ),
        ]

        result = discover_samples.discover_samples(
            self.repo_root,
            self.enabled,
            event_name="pull_request",
            base_sha="deadbeef",
        )

        self.assertEqual(result, ["sample-go"])
        self.assertEqual(mock_run.call_count, 2)
        second_args = mock_run.call_args_list[1].args[0]
        self.assertEqual(
            second_args,
            [
                "git",
                "diff",
                "--name-only",
                "--no-renames",
                "-z",
                "deadbeef",
                "HEAD",
            ],
        )


if __name__ == "__main__":
    unittest.main()
