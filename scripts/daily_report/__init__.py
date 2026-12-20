"""每日简报：采集、JSON 校验、Markdown 与 1080px 科技感海报渲染。"""

from __future__ import annotations

from .cli import main
from .collect import collect
from .markdown_report import render_markdown
from .models import Entry, Report
from .poster import render_poster_svg

__all__ = ["Entry", "Report", "collect", "main", "render_markdown", "render_poster_svg"]
