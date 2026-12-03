"""Bounded same-site crawler with keyword matching."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import time
from typing import Callable, Iterable, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urldefrag, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from .extract import ParsedDocument, extract_document
from .search import KeywordMatcher, MatchResult


DEFAULT_USER_AGENT = "web-finder/0.1 (+https://github.com/)"
HTML_CONTENT_TYPES = ("text/html", "application/xhtml+xml")


@dataclass(frozen=True)
class FetchResponse:
    requested_url: str
    final_url: str
    status: int
    content_type: str
    body: bytes
    error: str = ""


@dataclass(frozen=True)
class CrawlConfig:
    max_depth: int = 2
    max_pages: int = 100
    include_subdomains: bool = False
    user_agent: str = DEFAULT_USER_AGENT
    timeout: float = 15.0
    request_delay: float = 0.8


@dataclass(frozen=True)
class CrawlMatch:
    document: ParsedDocument
    match: MatchResult


@dataclass(frozen=True)
class CrawlStats:
    pages_scanned: int
    robots_blocked: int
    non_html_skipped: int
    errors: tuple[str, ...]
    page_limit_reached: bool
    pages_discovered: int


@dataclass(frozen=True)
class CrawlReport:
    start_url: str
    keywords: tuple[str, ...]
    mode: str
    results: tuple[CrawlMatch, ...]
    stats: CrawlStats


def normalize_url(url: str) -> str:
    url, _fragment = urldefrag(url.strip())
    parts = urlsplit(url)
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc:
        raise ValueError(f"unsupported URL: {url}")
    return urlunsplit(
        (
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path or "/",
            parts.query,
            "",
        )
    )


def http_fetcher(
    url: str,
    *,
    user_agent: str = DEFAULT_USER_AGENT,
    timeout: float = 15.0,
) -> FetchResponse:
    request = Request(
        url,
        headers={
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return FetchResponse(
                requested_url=url,
                final_url=response.geturl(),
                status=response.status,
                content_type=response.headers.get("Content-Type", ""),
                body=response.read(),
            )
    except HTTPError as exc:
        return FetchResponse(
            requested_url=url,
            final_url=exc.geturl() or url,
            status=exc.code,
            content_type=exc.headers.get("Content-Type", "") if exc.headers else "",
            body=exc.read(),
            error=f"HTTP {exc.code}",
        )
    except URLError as exc:
        return FetchResponse(
            requested_url=url,
            final_url=url,
            status=0,
            content_type="",
            body=b"",
            error=str(exc.reason),
        )


class WebsiteCrawler:
    def __init__(
        self,
        start_url: str,
        keywords: Iterable[str],
        *,
        config: Optional[CrawlConfig] = None,
        mode: str = "any",
        fetcher: Optional[Callable[[str], FetchResponse]] = None,
        can_fetch: Optional[Callable[[str], bool]] = None,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        self.start_url = normalize_url(start_url)
        self.config = config or CrawlConfig()
        self.matcher = KeywordMatcher(keywords, mode=mode)
        if self.config.max_depth < 0:
            raise ValueError("max_depth must not be negative")
        if self.config.max_pages < 1:
            raise ValueError("max_pages must be positive")
        if self.config.request_delay < 0:
            raise ValueError("request_delay must not be negative")
        self._fetcher = fetcher or (
            lambda url: http_fetcher(
                url,
                user_agent=self.config.user_agent,
                timeout=self.config.timeout,
            )
        )
        self._can_fetch = can_fetch or (lambda _url: True)
        self._sleeper = sleeper

    def _same_site(self, candidate: str) -> bool:
        start_host = (urlsplit(self.start_url).hostname or "").lower()
        host = (urlsplit(candidate).hostname or "").lower()
        if self.config.include_subdomains:
            return host == start_host or host.endswith("." + start_host)
        return host == start_host

    def _queue_links(
        self,
        queue: deque[tuple[str, int]],
        seen: set[str],
        document: ParsedDocument,
        depth: int,
    ) -> None:
        if depth >= self.config.max_depth:
            return
        for link in document.links:
            try:
                normalized = normalize_url(link)
            except ValueError:
                continue
            if normalized in seen or not self._same_site(normalized):
                continue
            queue.append((normalized, depth + 1))

    def run(self) -> CrawlReport:
        queue = deque([(self.start_url, 0)])
        seen: set[str] = set()
        results = []
        errors = []
        pages_scanned = 0
        robots_blocked = 0
        non_html_skipped = 0
        page_limit_reached = False

        while queue:
            if pages_scanned >= self.config.max_pages:
                page_limit_reached = True
                break
            url, depth = queue.popleft()
            if url in seen:
                continue
            seen.add(url)
            if not self._same_site(url):
                continue
            if not self._can_fetch(url):
                robots_blocked += 1
                continue

            pages_scanned += 1
            response = self._fetcher(url)
            if response.error or response.status >= 400:
                errors.append(f"{url}: {response.error or f'HTTP {response.status}'}")
                continue
            content_type = response.content_type.lower()
            if content_type and not any(
                value in content_type for value in HTML_CONTENT_TYPES
            ):
                non_html_skipped += 1
                continue

            document = extract_document(
                response.final_url,
                response.body,
                content_type=response.content_type,
            )
            match = self.matcher.match(document)
            if match is not None:
                results.append(CrawlMatch(document=document, match=match))
            self._queue_links(queue, seen, document, depth)
            if queue and self.config.request_delay:
                self._sleeper(self.config.request_delay)

        results.sort(
            key=lambda item: (item.match.score, item.document.url),
            reverse=True,
        )
        return CrawlReport(
            start_url=self.start_url,
            keywords=self.matcher.keywords,
            mode=self.matcher.mode,
            results=tuple(results),
            stats=CrawlStats(
                pages_scanned=pages_scanned,
                robots_blocked=robots_blocked,
                non_html_skipped=non_html_skipped,
                errors=tuple(errors),
                page_limit_reached=page_limit_reached,
                pages_discovered=len(seen),
            ),
        )
