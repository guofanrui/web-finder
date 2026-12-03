"""Machine-readable and readable search reports."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

from .crawler import CrawlReport


@dataclass(frozen=True)
class ReportPaths:
    markdown_path: Path
    json_path: Path


def report_to_dict(report: CrawlReport) -> dict:
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "start_url": report.start_url,
        "keywords": list(report.keywords),
        "mode": report.mode,
        "stats": {
            "pages_scanned": report.stats.pages_scanned,
            "pages_discovered": report.stats.pages_discovered,
            "robots_blocked": report.stats.robots_blocked,
            "non_html_skipped": report.stats.non_html_skipped,
            "page_limit_reached": report.stats.page_limit_reached,
            "errors": list(report.stats.errors),
        },
        "results": [
            {
                "url": item.document.url,
                "title": item.document.title,
                "score": item.match.score,
                "matched_terms": list(item.match.matched_terms),
                "snippets": list(item.match.snippets),
            }
            for item in report.results
        ],
    }


def render_markdown(report: CrawlReport) -> str:
    lines = [
        "# Website Keyword Search Results",
        "",
        f"- Start URL: {report.start_url}",
        f"- Keywords: {', '.join(report.keywords)}",
        f"- Match mode: {report.mode}",
        f"- Pages scanned: {report.stats.pages_scanned}",
        f"- Matching pages: {len(report.results)}",
    ]
    if report.stats.page_limit_reached:
        lines.append("- Warning: the page limit was reached; results may be incomplete.")
    if report.stats.robots_blocked:
        lines.append(f"- URLs blocked by robots.txt: {report.stats.robots_blocked}")
    if report.stats.errors:
        lines.append(f"- Fetch errors: {len(report.stats.errors)}")
    lines.append("")

    if not report.results:
        lines.extend(
            [
                "No matching pages were found. Try different keywords or raise the crawl limits.",
                "",
            ]
        )
        return "\n".join(lines)

    for index, item in enumerate(report.results, start=1):
        title = item.document.title or "(untitled page)"
        lines.extend(
            [
                f"## {index}. {title}",
                "",
                f"- URL: {item.document.url}",
                f"- Score: {item.match.score}",
                f"- Matched: {', '.join(item.match.matched_terms)}",
                "",
            ]
        )
        for snippet in item.match.snippets:
            lines.append(f"> {snippet}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_reports(report: CrawlReport, output_dir: Path) -> ReportPaths:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    markdown_path = output_dir / "results.md"
    json_path = output_dir / "results.json"
    markdown_path.write_text(render_markdown(report), encoding="utf-8")
    json_path.write_text(
        json.dumps(report_to_dict(report), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return ReportPaths(markdown_path=markdown_path, json_path=json_path)
