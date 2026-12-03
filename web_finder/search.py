"""Keyword matching and context extraction."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Optional
import unicodedata

from .extract import ParsedDocument


@dataclass(frozen=True)
class MatchResult:
    matched_terms: tuple[str, ...]
    score: int
    snippets: tuple[str, ...]


def _normalize(value: str) -> str:
    return re.sub(
        r"\s+",
        " ",
        unicodedata.normalize("NFKC", value),
    ).strip().casefold()


class KeywordMatcher:
    def __init__(self, keywords, *, mode: str = "any", context_chars: int = 110):
        normalized = []
        for keyword in keywords:
            value = _normalize(str(keyword))
            if value:
                normalized.append(value)
        if not normalized:
            raise ValueError("at least one non-empty keyword is required")
        if mode not in {"any", "all"}:
            raise ValueError("mode must be 'any' or 'all'")
        self.keywords = tuple(dict.fromkeys(normalized))
        self.mode = mode
        self.context_chars = max(20, context_chars)

    def match(self, document: ParsedDocument) -> Optional[MatchResult]:
        title = _normalize(document.title)
        text = _normalize(document.text)
        matched = tuple(keyword for keyword in self.keywords if keyword in text or keyword in title)
        if not matched:
            return None
        if self.mode == "all" and len(matched) != len(self.keywords):
            return None

        snippets = []
        total_occurrences = 0
        for keyword in matched:
            occurrences = list(re.finditer(re.escape(keyword), text))
            total_occurrences += len(occurrences)
            if not occurrences and keyword in title:
                snippets.append(document.title)
            for occurrence in occurrences[:2]:
                start = max(0, occurrence.start() - self.context_chars)
                end = min(len(text), occurrence.end() + self.context_chars)
                snippet = text[start:end].strip()
                if start:
                    snippet = "…" + snippet
                if end < len(text):
                    snippet += "…"
                snippets.append(snippet)
                if len(snippets) >= 3:
                    break
            if len(snippets) >= 3:
                break

        title_bonus = 5 * sum(1 for keyword in matched if keyword in title)
        score = title_bonus + 3 * len(matched) + min(total_occurrences, 10)
        return MatchResult(
            matched_terms=matched,
            score=score,
            snippets=tuple(dict.fromkeys(snippets)),
        )
