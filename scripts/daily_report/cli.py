"""命令行入口：collect / render。"""

from __future__ import annotations

import argparse
import builtins
import json
import os
import sys
from collections.abc import Awaitable, Sequence
from typing import Protocol, cast

from .collect import collect
from .markdown_report import render_markdown
from .models import Report, report_from_dict, report_to_dict
from .poster import render_poster_svg


class PosterRenderer(Protocol):
    """wxpilot 宿主注入的异步回调。"""

    def __call__(
        self, *, svg: str, name: str | None = None
    ) -> Awaitable[object]:
        ...


def _poster_callback() -> PosterRenderer | None:
    candidate: object = getattr(builtins, "sb_render_poster", None)
    if callable(candidate):
        return cast(PosterRenderer, candidate)
    return None


async def write_outputs(report: Report, fmt: str, out_dir: str) -> list[str]:
    base = os.path.join(out_dir, "daily-report-" + report.date)

    if fmt == "md":
        os.makedirs(out_dir, exist_ok=True)
        path = base + ".md"
        with open(path, "w", encoding="utf-8") as f:
            f.write(render_markdown(report) + "\n")
    elif fmt == "png":
        renderer = _poster_callback()
        if renderer is None:
            raise RuntimeError("当前环境不支持图片渲染：请在 wxpilot 中运行该技能")
        svg_text = render_poster_svg(report)
        result = await renderer(
            svg=svg_text, name=f"daily-report-{report.date}.png"
        )
        print(json.dumps(result, ensure_ascii=False))
        return []
    else:
        raise ValueError(f"未知输出格式：{fmt}")

    return [path]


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
            raise ValueError("--stdout 只支持 -f md；PNG 需要通过宿主回调渲染并发送")
        print(render_markdown(report))
        return
    for path in await write_outputs(report, fmt, out_dir):
        print(os.path.abspath(path))


def _load_json(value: str) -> object:
    """`json` 参数既可以是文件路径，也可以是直接传入的 JSON 文本（沙盒里无法写文件）。"""
    if value.lstrip().startswith("{"):
        return json.loads(value)
    with open(value, encoding="utf-8") as f:
        return json.load(f)


async def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="每日简报：国内热点 / 国际热点 / GitHub 热门")
    sub = parser.add_subparsers(dest="command")

    p_collect = sub.add_parser("collect", help="抓取各资讯源，输出待总结的 JSON")
    p_collect.add_argument("--out-dir", default="out", help="输出目录（默认 out/）")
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
    p_render.add_argument("--out-dir", default="out", help="输出目录（默认 out/）")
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
