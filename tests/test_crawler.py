import unittest

from web_finder.crawler import CrawlConfig, FetchResponse, WebsiteCrawler


def page(url, links=(), text="study notes"):
    anchors = "".join(f'<a href="{href}">{href}</a>' for href in links)
    return (
        200,
        b"<html><head><title>Page</title></head><body>"
        + text.encode("utf-8")
        + anchors.encode("utf-8")
        + b"</body></html>",
        {"Content-Type": "text/html; charset=utf-8"},
    )


class CrawlerTests(unittest.TestCase):
    def test_follows_same_domain_links_and_ignores_external_links(self):
        requested = []
        responses = {
            "https://example.com/root": page(
                "https://example.com/root",
                links=("/notes", "https://other.test/page"),
            ),
            "https://example.com/notes": page(
                "https://example.com/notes",
                text="final review key points",
            ),
        }

        def fetcher(url):
            requested.append(url)
            status, body, headers = responses[url]
            return FetchResponse(
                requested_url=url,
                final_url=url,
                status=status,
                content_type=headers["Content-Type"],
                body=body,
            )

        crawler = WebsiteCrawler(
            "https://example.com/root",
            ("key points",),
            config=CrawlConfig(max_depth=1, max_pages=10),
            fetcher=fetcher,
        )

        report = crawler.run()

        self.assertEqual(
            requested,
            ["https://example.com/root", "https://example.com/notes"],
        )
        self.assertEqual(len(report.results), 1)
        self.assertEqual(report.results[0].document.url, "https://example.com/notes")

    def test_robots_denial_skips_request(self):
        requested = []

        def fetcher(url):
            requested.append(url)
            raise AssertionError("blocked URL must not be fetched")

        crawler = WebsiteCrawler(
            "https://example.com/private",
            ("secret",),
            config=CrawlConfig(max_depth=0, max_pages=1),
            fetcher=fetcher,
            can_fetch=lambda url: False,
        )

        report = crawler.run()

        self.assertEqual(requested, [])
        self.assertEqual(report.stats.robots_blocked, 1)

    def test_max_depth_stops_further_link_expansion(self):
        requested = []
        responses = {
            "https://example.com/root": page(
                "https://example.com/root",
                links=("/one",),
            ),
            "https://example.com/one": page(
                "https://example.com/one",
                links=("/two",),
            ),
        }

        def fetcher(url):
            requested.append(url)
            status, body, headers = responses[url]
            return FetchResponse(url, url, status, headers["Content-Type"], body)

        crawler = WebsiteCrawler(
            "https://example.com/root",
            ("notes",),
            config=CrawlConfig(max_depth=0, max_pages=10),
            fetcher=fetcher,
        )

        report = crawler.run()

        self.assertEqual(requested, ["https://example.com/root"])
        self.assertFalse(report.stats.page_limit_reached)

    def test_request_delay_is_applied_between_pages_only(self):
        responses = {
            "https://example.com/root": page(
                "https://example.com/root",
                links=("/one",),
            ),
            "https://example.com/one": page("https://example.com/one"),
        }
        sleeps = []

        def fetcher(url):
            status, body, headers = responses[url]
            return FetchResponse(url, url, status, headers["Content-Type"], body)

        crawler = WebsiteCrawler(
            "https://example.com/root",
            ("notes",),
            config=CrawlConfig(max_depth=1, max_pages=10, request_delay=0.5),
            fetcher=fetcher,
            sleeper=sleeps.append,
        )

        crawler.run()

        self.assertEqual(sleeps, [0.5])


if __name__ == "__main__":
    unittest.main()
