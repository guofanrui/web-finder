"""robots.txt policy lookup for the crawler."""

from __future__ import annotations

from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser


def _robots_url(start_url: str) -> str:
    parts = urlsplit(start_url)
    return f"{parts.scheme}://{parts.netloc}/robots.txt"


def make_robots_checker(
    start_url: str,
    *,
    user_agent: str,
    timeout: float,
) -> Callable[[str], bool]:
    robots_url = _robots_url(start_url)
    parser = RobotFileParser()
    parser.set_url(robots_url)

    try:
        request = Request(robots_url, headers={"User-Agent": user_agent})
        with urlopen(request, timeout=timeout) as response:
            parser.parse(response.read().decode("utf-8", errors="replace").splitlines())
    except HTTPError as exc:
        if exc.code in {401, 403}:
            parser.parse(["User-agent: *", "Disallow: /"])
        else:
            parser.parse(["User-agent: *", "Allow: /"])
    except URLError:
        parser.parse(["User-agent: *", "Allow: /"])

    return lambda url: parser.can_fetch(user_agent, url)
