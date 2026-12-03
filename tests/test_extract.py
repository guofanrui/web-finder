import unittest

from web_finder.extract import extract_document


class HtmlExtractionTests(unittest.TestCase):
    def test_uses_meta_charset_when_header_omits_it(self):
        html = (
            '<html><head><meta charset="gb18030"><title>课程</title></head>'
            "<body><main>期末考点</main></body></html>"
        ).encode("gb18030")

        document = extract_document(
            "https://example.com/gb",
            html,
            content_type="text/html",
        )

        self.assertEqual(document.title, "课程")
        self.assertIn("期末考点", document.text)

    def test_extracts_title_visible_text_and_absolute_links(self):
        html = b"""
        <html>
          <head><title>Course Notes</title><style>.hidden {display:none}</style></head>
          <body>
            <nav><a href="/home">Home</a></nav>
            <main>
              <h1>Final Review</h1>
              <p>Key ideas and exam focus.</p>
              <a href="/week-2">Week 2</a>
            </main>
            <script>window.secret = "do not index";</script>
          </body>
        </html>
        """

        document = extract_document(
            "https://example.com/notes",
            html,
            content_type="text/html; charset=utf-8",
        )

        self.assertEqual(document.title, "Course Notes")
        self.assertIn("Key ideas and exam focus.", document.text)
        self.assertNotIn("do not index", document.text)
        self.assertEqual(
            document.links,
            (
                "https://example.com/home",
                "https://example.com/week-2",
            ),
        )


if __name__ == "__main__":
    unittest.main()
