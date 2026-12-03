import json
import tempfile
import unittest
from pathlib import Path

from web_finder.crawler import CrawlMatch, CrawlReport, CrawlStats
from web_finder.extract import ParsedDocument
from web_finder.report import write_reports
from web_finder.search import MatchResult


class ReportTests(unittest.TestCase):
    def test_writes_markdown_and_json_results(self):
        report = CrawlReport(
            start_url="https://example.com/",
            keywords=("exam", "review"),
            mode="any",
            results=(
                CrawlMatch(
                    document=ParsedDocument(
                        url="https://example.com/notes",
                        title="Course Notes",
                        text="Exam review material.",
                        links=(),
                    ),
                    match=MatchResult(
                        matched_terms=("exam", "review"),
                        score=11,
                        snippets=("Exam review material.",),
                    ),
                ),
            ),
            stats=CrawlStats(
                pages_scanned=3,
                robots_blocked=1,
                non_html_skipped=0,
                errors=(),
                page_limit_reached=False,
                pages_discovered=4,
            ),
        )

        with tempfile.TemporaryDirectory() as tmp:
            output = write_reports(report, Path(tmp))
            markdown = output.markdown_path.read_text(encoding="utf-8")
            payload = json.loads(output.json_path.read_text(encoding="utf-8"))

        self.assertIn("Course Notes", markdown)
        self.assertIn("Exam review material.", markdown)
        self.assertEqual(payload["results"][0]["url"], "https://example.com/notes")
        self.assertEqual(payload["stats"]["pages_scanned"], 3)


if __name__ == "__main__":
    unittest.main()
