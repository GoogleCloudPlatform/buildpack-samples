"""Unit tests for enabled_samples."""

import pathlib
import tempfile
import unittest

import enabled_samples


class LoadEnabledSamplesTest(unittest.TestCase):
    """Tests for enabled_samples.load_enabled_samples."""

    def setUp(self) -> None:
        super().setUp()
        self._temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp_dir.cleanup)
        self.repo_root = pathlib.Path(self._temp_dir.name)
        (self.repo_root / ".github").mkdir()

    def _write_list(self, content: str) -> None:
        list_path = self.repo_root / enabled_samples.ENABLED_SAMPLES_REL_PATH
        list_path.write_text(content, encoding="utf-8")

    def test_loads_valid_entries_and_strips_comments(self) -> None:
        (self.repo_root / "sample-python").mkdir()
        (self.repo_root / "sample-go").mkdir()
        self._write_list(
            "# Header comment\n"
            "\n"
            "sample-python  # inline comment\n"
            "  sample-go  \n"
        )

        self.assertEqual(
            enabled_samples.load_enabled_samples(self.repo_root),
            ["sample-python", "sample-go"],
        )

    def test_missing_file_raises_file_not_found(self) -> None:
        with self.assertRaises(FileNotFoundError):
            enabled_samples.load_enabled_samples(self.repo_root)

    def test_duplicate_entry_raises_value_error(self) -> None:
        (self.repo_root / "sample-python").mkdir()
        self._write_list("sample-python\nsample-python\n")

        with self.assertRaisesRegex(ValueError, "Duplicate sample"):
            enabled_samples.load_enabled_samples(self.repo_root)

    def test_missing_directory_raises_value_error(self) -> None:
        self._write_list("sample-nonexistent\n")

        with self.assertRaisesRegex(ValueError, "direct child directory"):
            enabled_samples.load_enabled_samples(self.repo_root)

    def test_rejects_dot_dotdot_and_nested_paths(self) -> None:
        (self.repo_root / "a" / "b").mkdir(parents=True)
        for bad_entry in (".", "..", "a/b", "a\\b"):
            with self.subTest(bad_entry=bad_entry):
                self._write_list(f"{bad_entry}\n")
                with self.assertRaisesRegex(ValueError, "Invalid sample name"):
                    enabled_samples.load_enabled_samples(self.repo_root)

    def test_rejects_symlink_escaping_repo_root(self) -> None:
        with tempfile.TemporaryDirectory() as outside_dir:
            link_path = self.repo_root / "sample-escape"
            link_path.symlink_to(outside_dir)
            self._write_list("sample-escape\n")

            with self.assertRaisesRegex(ValueError, "direct child directory"):
                enabled_samples.load_enabled_samples(self.repo_root)


if __name__ == "__main__":
    unittest.main()
