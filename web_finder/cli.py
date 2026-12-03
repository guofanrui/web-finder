"""Command-line interface for web-finder."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Iterable, Optional, Sequence

from . import __version__
from .crawler import DEFAULT_USER_AGENT, CrawlConfig, WebsiteCrawler
from .report import write_reports
from .robots import make_robots_checker


def _prompt_keywords() -> list[str]:
    raw = input("Keywords (comma-separated): ").strip()
    return [value.strip() for value in raw.replace("，", ",").split(",") if value.strip()]


def _expand_keywords(values: Iterable[str]) -> list[str]:
    expanded = []
    for value in values:
        expanded.extend(
            item.strip()
            for item in value.replace("，", ",").split(",")
            if item.strip()
        )
    return list(dict.fromkeys(expanded))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="web-finder",
        description="Crawl a website and find pages containing selected keywords.",
    )
    parser.add_argument("url", nargs="?", help="Starting URL, for example https://example.com/")
    parser.add_argument(
        "-k",
        "--keyword",
        action="append",
        default=[],
        help="Keyword to find. Repeat the flag or separate keywords with commas.",
    )
    parser.add_argument(
        "--match",
        choices=("any", "all"),
        default="any",
        help="Require any keyword or all keywords on a page.",
    )
    parser.add_argument("--max-depth", type=int, default=2, help="Maximum link depth.")
    parser.add_argument("--max-pages", type=int, default=100, help="Maximum HTML pages.")
    parser.add_argument(
        "--delay",
        type=float,
        default=0.8,
        help="Minimum delay in seconds between page requests.",
    )
    parser.add_argument("--timeout", type=float, default=15.0, help="Request timeout.")
    parser.add_argument(
        "--include-subdomains",
        action="store_true",
        help="Follow links on subdomains of the starting host.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("web-finder-output"),
        help="Directory for results.md and results.json.",
    )
    parser.add_argument(
        "--user-agent",
        default=DEFAULT_USER_AGENT,
        help="HTTP User-Agent.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    url = args.url
    if not url:
        if not sys.stdin.isatty():
            parser.error("a starting URL is required")
        url = input("Starting URL: ").strip()

    keywords = _expand_keywords(args.keyword)
    if not keywords:
        if not sys.stdin.isatty():
            parser.error("at least one --keyword is required")
        keywords = _prompt_keywords()
    if not keywords:
        parser.error("at least one non-empty keyword is required")
    if args.max_depth < 0:
        parser.error("--max-depth must not be negative")
    if args.max_pages < 1:
        parser.error("--max-pages must be positive")
    if args.delay < 0:
        parser.error("--delay must not be negative")
    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    try:
        can_fetch = make_robots_checker(
            url,
            user_agent=args.user_agent,
            timeout=args.timeout,
        )
        crawler = WebsiteCrawler(
            url,
            keywords,
            config=CrawlConfig(
                max_depth=args.max_depth,
                max_pages=args.max_pages,
                include_subdomains=args.include_subdomains,
                user_agent=args.user_agent,
                timeout=args.timeout,
                request_delay=args.delay,
            ),
            mode=args.match,
            can_fetch=can_fetch,
        )
        report = crawler.run()
        paths = write_reports(report, args.output)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("stopped", file=sys.stderr)
        return 130

    print(f"Scanned {report.stats.pages_scanned} page(s).")
    print(f"Found {len(report.results)} matching page(s).")
    if report.stats.robots_blocked:
        print(f"Skipped {report.stats.robots_blocked} URL(s) blocked by robots.txt.")
    if report.stats.page_limit_reached:
        print("warning: page limit reached; results may be incomplete.", file=sys.stderr)
    print(f"Markdown: {paths.markdown_path}")
    print(f"JSON: {paths.json_path}")
    return 0
