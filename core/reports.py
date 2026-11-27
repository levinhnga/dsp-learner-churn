"""Publish a timestamped link to a Great Expectations Data Docs page."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path


def publish_report(site_dir: Path, now: datetime | None = None) -> str:
    """Write ``report_<stamp>.html`` that opens the latest validation page.

    The redirect keeps the Data Docs CSS and images, which live next to the
    generated validation HTML. Opening the report in a browser renders it.
    """
    site_dir.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%d_%H-%M-%S")
    target = _latest_validation_page(site_dir)
    name = f"report_{stamp}.html"
    href = target or "index.html"
    page = (
        "<!DOCTYPE html><html><head>"
        f'<meta http-equiv="refresh" content="0; url={href}">'
        f'<title>Data Docs {stamp}</title></head><body>'
        f'<p><a href="{href}">Open Great Expectations Data Docs</a></p>'
        "</body></html>"
    )
    (site_dir / name).write_text(page, encoding="utf-8")
    return name


def _latest_validation_page(site_dir: Path) -> str | None:
    pages = [
        path
        for path in site_dir.rglob("*.html")
        if "validations" in path.parts and not path.name.startswith("report_")
    ]
    if not pages:
        return None
    newest = max(pages, key=lambda path: path.stat().st_mtime)
    return newest.relative_to(site_dir).as_posix()
