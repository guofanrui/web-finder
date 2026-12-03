import unittest

from web_finder.extract import ParsedDocument
from web_finder.search import KeywordMatcher


class KeywordMatcherTests(unittest.TestCase):
    def setUp(self):
        self.document = ParsedDocument(
            url="https://example.com/notes",
            title="Final Review",
            text=(
                "The first section explains exam formats and scoring. "
                "The second section lists the key points for final review."
            ),
            links=(),
        )

    def test_any_mode_returns_matched_terms_and_context(self):
        matcher = KeywordMatcher(("missing", "key points"), mode="any")

        result = matcher.match(self.document)

        self.assertIsNotNone(result)
        self.assertEqual(result.matched_terms, ("key points",))
        self.assertIn("second section", result.snippets[0])
        self.assertIn("key points", result.snippets[0])

    def test_all_mode_rejects_page_when_one_keyword_is_missing(self):
        matcher = KeywordMatcher(("exam", "missing"), mode="all")

        self.assertIsNone(matcher.match(self.document))

    def test_matching_is_case_insensitive_and_ignores_extra_spacing(self):
        matcher = KeywordMatcher(("FINAL   REVIEW",), mode="all")

        result = matcher.match(self.document)

        self.assertEqual(result.matched_terms, ("final review",))
        self.assertGreaterEqual(result.score, 5)

    def test_empty_keywords_are_rejected(self):
        with self.assertRaises(ValueError):
            KeywordMatcher((" ",), mode="any")


if __name__ == "__main__":
    unittest.main()
