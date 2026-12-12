"""Engine tests for Replace with Space.

Each test runs the real script the way the Quick Action does, with an empty
environment apart from HOME and TMPDIR, against files made in a private
temporary folder. They pass on Linux as well as macOS.

    python3 -m unittest discover -s tests
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "src" / "replace_with_space.sh"
TIME_LIMIT = 20


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.base = Path(self.work.name)
        self.home = self.base / "home"
        self.home.mkdir()
        self.files = self.base / "files"
        self.files.mkdir()

    def tearDown(self):
        self.work.cleanup()

    def make(self, *names, folder=False):
        paths = []
        for name in names:
            path = self.files / name
            if folder:
                path.mkdir()
            else:
                path.write_text(name)
            paths.append(path)
        return paths

    def run_engine(self, *paths):
        # QUIET turns off the notification, so a test run does not fill the
        # screen. The time limit turns a stall into a clear failure.
        environment = {"HOME": str(self.home), "TMPDIR": str(self.base), "REPLACE_WITH_SPACE_QUIET": "1"}
        return subprocess.run(["/bin/bash", str(ENGINE), *map(str, paths)],
                              env=environment, capture_output=True, text=True, check=True, timeout=TIME_LIMIT)

    def names(self):
        return sorted(os.listdir(self.files))

    def log_lines(self):
        log = self.home / "Library" / "Logs" / "Replace with Space" / "renames.log"
        return log.read_text().splitlines() if log.exists() else []

    def assert_renames(self, pairs):
        paths = self.make(*pairs)
        self.run_engine(*paths)
        self.assertEqual(self.names(), sorted(pairs.values()))

    def test_common_symbols_become_spaces(self):
        self.assert_renames({
            "my_vacation_photo.JPG": "my vacation photo.JPG",
            "data%20export+final.csv": "data export final.csv",
            "My.Movie.2020.mkv": "My Movie 2020.mkv",
            "hello-world.txt": "hello world.txt",
        })

    def test_dates_versions_and_spaced_separators_are_kept(self):
        self.assert_renames({
            "Report-Final-2026-12-11.docx": "Report Final 2026-12-11.docx",
            "notes_v1.2.txt": "notes v1.2.txt",
            "Artist - Song_Title.mp3": "Artist - Song Title.mp3",
            "St. Louis_trip.pdf": "St. Louis trip.pdf",
        })

    def test_percent_signs_between_words_become_spaces(self):
        self.assert_renames({
            "new_achievement-you%can+read.txt": "new achievement you can read.txt",
            "Sale 50% off.pdf": "Sale 50% off.pdf",
            "score_100%done.txt": "score 100%done.txt",
            "%leading.txt": "%leading.txt",
        })

    def test_extensions_are_kept(self):
        self.assert_renames({
            "backup_files.tar.gz": "backup files.tar.gz",
            "old_scan.PDF": "old scan.PDF",
            "no_extension": "no extension",
        })

    def test_runs_of_symbols_collapse_to_one_space(self):
        self.assert_renames({
            "__init__.py": "init.py",
            "a___b.txt": "a b.txt",
            "_leading_and_trailing_.txt": "leading and trailing.txt",
        })

    def test_accented_and_non_latin_names_pass_through(self):
        self.assert_renames({
            "café_crème-menu.pdf": "café crème menu.pdf",
            "日本_旅行.jpg": "日本 旅行.jpg",
        })

    def test_folders_have_no_extension_but_bundles_do(self):
        folder, bundle = self.make("project_v2.final", "Some_App.app", folder=True)
        inner = folder / "inside_file.txt"
        inner.write_text("x")
        self.run_engine(folder, bundle)
        self.assertEqual(self.names(), ["Some App.app", "project v2 final"])
        self.assertTrue((self.files / "project v2 final" / "inside_file.txt").exists(),
                        "files inside a selected folder must not be renamed")

    def test_never_overwrites(self):
        paths = self.make("x_y.txt", "x y.txt", "x-y.txt")
        self.run_engine(paths[0], paths[2])
        self.assertEqual(self.names(), ["x y 2.txt", "x y 3.txt", "x y.txt"])
        self.assertEqual((self.files / "x y.txt").read_text(), "x y.txt")

    def test_a_dangling_link_counts_as_taken(self):
        (self.files / "a b.txt").symlink_to(self.files / "nowhere")
        (original,) = self.make("a_b.txt")
        self.run_engine(original)
        self.assertIn("a b 2.txt", self.names())
        self.assertTrue((self.files / "a b.txt").is_symlink())

    def test_hidden_items_and_clean_names_are_left_alone(self):
        paths = self.make(".hidden_file", "already clean.txt")
        self.run_engine(*paths)
        self.assertEqual(self.names(), [".hidden_file", "already clean.txt"])
        self.assertEqual(self.log_lines(), [])

    def test_names_with_line_breaks_are_skipped(self):
        (path,) = self.make("two\nlines_here.txt")
        self.run_engine(path)
        self.assertEqual(self.names(), ["two\nlines_here.txt"])

    def test_relative_paths_are_refused(self):
        self.make("rel_path.txt")
        subprocess.run(["/bin/bash", str(ENGINE), "rel_path.txt"], cwd=self.files,
                       env={"HOME": str(self.home), "REPLACE_WITH_SPACE_QUIET": "1"},
                       capture_output=True, check=True, timeout=TIME_LIMIT)
        self.assertEqual(self.names(), ["rel_path.txt"])

    def test_names_that_look_like_options_are_safe(self):
        self.assert_renames({"-n_file.txt": "-n file.txt", "--help_me.txt": "--help me.txt",
                             "a--b..c.txt": "a b c.txt"})

    def test_every_rename_is_logged(self):
        paths = self.make("one_two.txt", "three-four.txt")
        self.run_engine(*paths)
        lines = self.log_lines()
        self.assertEqual(len(lines), 2)
        when, old, new = lines[0].split("\t")
        self.assertRegex(when, r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$")
        self.assertEqual(Path(old).name, "one_two.txt")
        self.assertEqual(Path(new).name, "one two.txt")

    def test_log_is_trimmed_past_one_megabyte(self):
        log_dir = self.home / "Library" / "Logs" / "Replace with Space"
        log_dir.mkdir(parents=True)
        (log_dir / "renames.log").write_text("old\tline\there\n" * 90000)
        (path,) = self.make("trim_me.txt")
        self.run_engine(path)
        log = (log_dir / "renames.log").read_text()
        self.assertLess(len(log), 600000)
        self.assertTrue(log.splitlines()[-1].endswith("trim me.txt"))
        self.assertTrue(all(line.count("\t") == 2 for line in log.splitlines()))

    def test_running_twice_changes_nothing_more(self):
        (path,) = self.make("again_and-again.txt")
        self.run_engine(path)
        self.run_engine(self.files / "again and again.txt")
        self.assertEqual(self.names(), ["again and again.txt"])
        self.assertEqual(len(self.log_lines()), 1)

    def test_missing_items_are_ignored(self):
        self.run_engine(self.files / "not_here.txt")
        self.assertEqual(self.names(), [])


if __name__ == "__main__":
    unittest.main()
