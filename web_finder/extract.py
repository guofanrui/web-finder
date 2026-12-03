"""Visible text and link extraction from HTML."""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser
import re
from typing import List
from urllib.parse import urljoin


SKIPPED_TAGS = {"script", "style", "noscript", "template", "svg"}
BLOCK_TAGS = {
    "address",
    "article",
    "aside",
    "blockquote",
    "br",
    "dd",
    "div",
    "dl",
    "dt",
    "figcaption",
    "figure",
    "footer",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "hr",
    "li",
    "main",
    "nav",
    "ol",
    "p",
    "pre",
    "section",
    "table",
    "td",
    "th",
    "tr",
    "ul",
}


@dataclass(frozen=True)
class ParsedDocument:
    url: str
    title: str
    text: str
    links: tuple[str, ...]


class _DocumentParser(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.title_parts: List[str] = []
        self.full_parts: List[str] = []
        self.primary_parts: List[str] = []
        self.links: List[str] = []
        self.skip_depth = 0
        self.title_depth = 0
        self.primary_depth = 0

    def _break_line(self, buffer: List[str]) -> None:
        if buffer and not buffer[-1].endswith("\n"):
            buffer.append("\n")

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        attributes = dict(attrs)
        if tag in SKIPPED_TAGS:
            self.skip_depth += 1
            return
        if tag == "title":
            self.title_depth += 1
        if tag in {"main", "article"}:
            self.primary_depth += 1
        if tag in BLOCK_TAGS:
            self._break_line(self.full_parts)
            if self.primary_depth:
                self._break_line(self.primary_parts)
        if tag == "a" and self.skip_depth == 0:
            href = (attributes.get("href") or "").strip()
            if href and not href.lower().startswith(("javascript:", "mailto:", "tel:")):
                self.links.append(urljoin(self.base_url, href))

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in SKIPPED_TAGS:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if tag == "title":
            self.title_depth = max(0, self.title_depth - 1)
        if tag in {"main", "article"}:
            self.primary_depth = max(0, self.primary_depth - 1)
        if tag in BLOCK_TAGS:
            self._break_line(self.full_parts)
            if self.primary_depth:
                self._break_line(self.primary_parts)

    def handle_data(self, data: str) -> None:
        if self.skip_depth:
            return
        if self.title_depth:
            self.title_parts.append(data)
        self.full_parts.append(data)
        if self.primary_depth:
            self.primary_parts.append(data)


def _clean_text(parts: List[str]) -> str:
    text = "".join(parts).replace("\xa0", " ")
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def decode_html(body: bytes, content_type: str) -> str:
    charset = "utf-8"
    match = re.search(r"charset=([A-Za-z0-9._-]+)", content_type, re.IGNORECASE)
    if match:
        charset = match.group(1)
    for candidate in (charset, "utf-8", "gb18030"):
        try:
            return body.decode(candidate)
        except (LookupError, UnicodeDecodeError):
            continue
    return body.decode("utf-8", errors="replace")


def extract_document(
    url: str,
    body: bytes,
    *,
    content_type: str = "",
) -> ParsedDocument:
    parser = _DocumentParser(url)
    parser.feed(decode_html(body, content_type))
    full_text = _clean_text(parser.full_parts)
    primary_text = _clean_text(parser.primary_parts)
    text = primary_text if len(primary_text) >= 80 else full_text
    title = re.sub(r"\s+", " ", "".join(parser.title_parts)).strip()
    return ParsedDocument(
        url=url,
        title=title,
        text=text,
        links=tuple(dict.fromkeys(parser.links)),
    )
