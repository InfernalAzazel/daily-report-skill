"""命令行入口：collect / render。"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from .collect import collect
from .markdown_report import render_markdown
from .models import Report, report_from_dict, report_to_dict
from .poster import render_poster_svg

_FONT_FALLBACKS = (
    (
        'font-family="PingFang SC"',
        'font-family="PingFang SC, Noto Sans CJK SC, Noto Sans SC, Hiragino Sans GB, Microsoft YaHei, sans-serif"',
    ),
    (
        'font-family="SF Pro Display"',
        'font-family="SF Pro Display, Noto Sans CJK SC, Noto Sans SC, Segoe UI, Helvetica Neue, Arial, sans-serif"',
    ),
    (
        'font-family="Menlo"',
        'font-family="Menlo, Noto Sans Mono CJK SC, Consolas, DejaVu Sans Mono, monospace"',
    ),
)
_SVG_SIZE = re.compile(r'<svg[^>]*width="([\d.]+)"[^>]*height="([\d.]+)"')


def _default_scratch_dir() -> str:
    return "out"


def _default_output_dir() -> str:
    # 沙盒里只有当前目录的 output/ 会被收集发送；本机沿用 out/。
    return "output" if os.environ.get("WXPILOT_SKILL_DIR") else "out"


def _chromium() -> str:
    for name in ("chromium", "chromium-browser", "google-chrome"):
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError("没有找到 Chromium，无法渲染 PNG 海报")


def _font_fallbacks(svg: str) -> str:
    for source, target in _FONT_FALLBACKS:
        svg = svg.replace(source, target)
    return svg


def _render_png(svg: str, path: str) -> None:
    match = _SVG_SIZE.search(svg)
    if not match:
        raise ValueError("SVG 缺少明确的宽高")
    width = round(float(match.group(1)))
    height = round(float(match.group(2)))
    chromium = _chromium()
    target = os.path.abspath(path)
    with tempfile.TemporaryDirectory() as tmp:
        svg_path = Path(tmp) / "poster.svg"
        svg_path.write_text(_font_fallbacks(svg), encoding="utf-8")
        subprocess.run(
            [
                chromium,
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--hide-scrollbars",
                f"--window-size={width},{height}",
                f"--screenshot={target}",
                svg_path.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


async def write_outputs(report: Report, fmt: str, out_dir: str) -> list[str]:
    base = os.path.join(out_dir, "daily-report-" + report.date)
    os.makedirs(out_dir, exist_ok=True)
    if fmt == "md":
        path = base + ".md"
        with open(path, "w", encoding="utf-8") as f:
            f.write(render_markdown(report) + "\n")
        return [path]
    if fmt == "png":
        path = base + ".png"
        _render_png(render_poster_svg(report), path)
        return [path]
    raise ValueError(f"未知输出格式：{fmt}")


def cmd_collect(out_dir: str, to_stdout: bool = False) -> None:
    report = collect()
    payload = report_to_dict(report)
    if to_stdout:
        print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
        return
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"raw-{report.date}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"已采集 {len(report.entries)} 条；把标题/摘要总结成中文后运行 render", file=sys.stderr)
    print(os.path.abspath(path))


async def cmd_render(json_input: str, fmt: str, out_dir: str, to_stdout: bool = False) -> None:
    report = report_from_dict(_load_json(json_input))
    if to_stdout:
        if fmt != "md":
            raise ValueError("--stdout 只支持 -f md")
        print(render_markdown(report))
        return
    for path in await write_outputs(report, fmt, out_dir):
        print(os.path.abspath(path))


def _load_json(value: str) -> object:
    """`json` 参数既可以是文件路径，也可以是直接传入的 JSON 文本。"""
    if value.lstrip().startswith("{"):
        return json.loads(value)
    with open(value, encoding="utf-8") as f:
        return json.load(f)


async def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="每日简报：国内热点 / 国际热点 / GitHub 热门")
    sub = parser.add_subparsers(dest="command")

    p_collect = sub.add_parser("collect", help="抓取各资讯源，输出待总结的 JSON")
    p_collect.add_argument("--out-dir", default=_default_scratch_dir(), help="输出目录（默认 out/）")
    p_collect.add_argument("--stdout", action="store_true", help="只把 JSON 打印到 stdout，不写文件")

    p_render = sub.add_parser("render", help="用总结后的 JSON 渲染报告")
    p_render.add_argument("json", help="总结后的 JSON 路径，或直接传 JSON 文本（以 { 开头）")
    p_render.add_argument(
        "-f",
        "--format",
        choices=("md", "png"),
        default="png",
        help="png = 科技感海报（默认），md = Markdown",
    )
    p_render.add_argument("--out-dir", default=_default_output_dir(), help="输出目录（本机默认 out/，沙盒默认 output/）")
    p_render.add_argument(
        "--stdout",
        action="store_true",
        help="只把 Markdown 打印到 stdout，不写文件（仅 -f md）",
    )

    args: argparse.Namespace = parser.parse_args(argv)
    command: str | None = args.command
    if command == "collect":
        out_dir: str = args.out_dir
        cmd_collect(out_dir, to_stdout=bool(args.stdout))
    elif command == "render":
        try:
            json_input: str = args.json
            fmt: str = args.format
            out_dir = args.out_dir
            await cmd_render(json_input, fmt, out_dir, to_stdout=bool(args.stdout))
        except (OSError, ValueError, TypeError, RuntimeError) as exc:
            print("❌ " + str(exc), file=sys.stderr)
            sys.exit(1)
    else:
        parser.print_help()
