import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def test_help_lists_input_and_crawl_controls(self):
        result = subprocess.run(
            [sys.executable, "-m", "web_finder", "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        for value in (
            "--keyword",
            "--match",
            "--max-depth",
            "--max-pages",
            "--output",
        ):
            self.assertIn(value, result.stdout)


if __name__ == "__main__":
    unittest.main()
