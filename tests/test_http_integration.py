from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import unittest

from web_finder.crawler import CrawlConfig, WebsiteCrawler, http_fetcher
from web_finder.robots import make_robots_checker


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        pages = {
            "/robots.txt": ("text/plain", "User-agent: *\nDisallow: /private\n"),
            "/": (
                "text/html; charset=utf-8",
                '<a href="/allowed">Allowed</a>'
                '<a href="/private">Private</a>'
                '<a href="/paper.pdf">PDF</a>',
            ),
            "/allowed": (
                "text/html; charset=utf-8",
                "<main>Final review key points</main>"
                '<a href="/deep">Deep</a>',
            ),
            "/deep": ("text/html; charset=utf-8", "<main>More key points</main>"),
            "/private": ("text/html; charset=utf-8", "<main>key points</main>"),
            "/paper.pdf": ("application/pdf", "key points"),
        }
        content_type, body = pages.get(self.path, ("text/plain", "not found"))
        status = 200 if self.path in pages else 404
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        pass


class HttpIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}/"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_robots_policy_blocks_disallowed_path(self):
        checker = make_robots_checker(
            self.base_url,
            user_agent="web-finder-test",
            timeout=2,
        )

        self.assertTrue(checker(self.base_url + "allowed"))
        self.assertFalse(checker(self.base_url + "private"))

    def test_crawler_runs_over_real_http_and_skips_robots_and_pdf(self):
        user_agent = "web-finder-test"
        checker = make_robots_checker(
            self.base_url,
            user_agent=user_agent,
            timeout=2,
        )
        crawler = WebsiteCrawler(
            self.base_url,
            ("key points",),
            config=CrawlConfig(
                max_depth=2,
                max_pages=10,
                user_agent=user_agent,
                timeout=2,
            ),
            fetcher=partial(http_fetcher, user_agent=user_agent, timeout=2),
            can_fetch=checker,
        )

        report = crawler.run()

        urls = {item.document.url for item in report.results}
        self.assertEqual(
            urls,
            {self.base_url + "allowed", self.base_url + "deep"},
        )
        self.assertEqual(report.stats.non_html_skipped, 1)
        self.assertGreaterEqual(report.stats.robots_blocked, 1)


if __name__ == "__main__":
    unittest.main()
