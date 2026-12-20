"""纯 Python 文字度量与换行：生成 SVG 不再依赖 cairo。

宽度按字体类别、字重和 East Asian Width 近似，足够做换行和卡片布局；
真正的栅格化由 Chromium 无头截图完成。
"""

from __future__ import annotations

import functools
import re
import unicodedata
from typing import Final

FONT_SANS = "PingFang SC"
FONT_DISPLAY = "SF Pro Display"
FONT_MONO = "Menlo"

_GLYPH_FALLBACKS: Final[dict[str, str]] = {"×": "x", "✦": ""}
_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./+#:%@'-]*|\s+|.", re.DOTALL)
_NO_LINE_START = set("，。！？；：、）」』】》…·")
_NO_LINE_END = set("（「『【《")

_MONO_ADVANCE = 0.602
_LATIN_LOWER = 0.53
_LATIN_UPPER = 0.63
_LATIN_NARROW = 0.30
_LATIN_WIDE = 0.86
_BOLD_FACTOR = 1.03


def display_text(text: str) -> str:
    """部分字体缺字时做静态替换，避免渲染器逐字回退不一致。"""
    for bad, good in _GLYPH_FALLBACKS.items():
        text = text.replace(bad, good)
    return text


def _is_wide(ch: str) -> bool:
    return unicodedata.east_asian_width(ch) in ("W", "F")


def _char_units(ch: str, weight: str) -> float:
    if _is_wide(ch):
        return 1.0
    if ch == " ":
        return 0.33
    if ch.isdigit() or ch.isupper():
        units = _LATIN_UPPER
    elif ch in "ilI.,:;'|!":
        units = _LATIN_NARROW
    elif ch in "mwMW@%":
        units = _LATIN_WIDE
    else:
        units = _LATIN_LOWER
    return units * (_BOLD_FACTOR if weight == "bold" else 1.0)


@functools.lru_cache(maxsize=16384)
def text_width(text: str, family: str, size: float, weight: str, spacing: float = 0.0) -> float:
    shown = display_text(text)
    if not shown:
        return 0.0
    if family == FONT_MONO:
        width = len(shown) * _MONO_ADVANCE * size
    else:
        width = sum(_char_units(ch, weight) for ch in shown) * size
    return width + max(0, len(shown) - 1) * spacing


@functools.lru_cache(maxsize=256)
def _font_metrics(family: str, size: float, weight: str) -> tuple[float, float, float]:
    """近似 ascent / descent / height，只用于把文字垂直居中到行高。"""
    if family == FONT_MONO:
        ascent, descent = size * 0.86, size * 0.22
    elif family == FONT_DISPLAY:
        ascent, descent = size * 0.90, size * 0.21
    else:
        factor = _BOLD_FACTOR if weight == "bold" else 1.0
        ascent, descent = size * 0.88 * factor, size * 0.22 * factor
    return ascent, descent, ascent + descent


def baseline_offset(family: str, size: float, weight: str, line_height: float) -> float:
    ascent, _descent, height = _font_metrics(family, size, weight)
    return (line_height - height) / 2 + ascent


def _fits(text: str, family: str, size: float, weight: str, max_width: float, spacing: float) -> bool:
    return text_width(text.rstrip(), family, size, weight, spacing) <= max_width


def _split_long_token(
    token: str, family: str, size: float, weight: str, max_width: float, spacing: float
) -> list[str]:
    lines: list[str] = []
    line = ""
    for char in token:
        if line and text_width(line + char, family, size, weight, spacing) > max_width:
            lines.append(line)
            line = char
        else:
            line += char
    if line:
        lines.append(line)
    return lines


def _start_line(
    token: str, family: str, size: float, weight: str, max_width: float, spacing: float
) -> tuple[list[str], str]:
    if len(token) > 1 and text_width(token, family, size, weight, spacing) > max_width:
        parts = _split_long_token(token, family, size, weight, max_width, spacing)
        return parts[:-1], parts[-1]
    return [], token


def _trailing_open_punctuation(line: str) -> tuple[str, str]:
    stripped = line.rstrip()
    moved = ""
    while stripped and stripped[-1] in _NO_LINE_END:
        moved = stripped[-1] + moved
        stripped = stripped[:-1]
    return stripped, moved


def wrap(text: str, family: str, size: float, weight: str, max_width: float, spacing: float = 0.0) -> list[str]:
    text = display_text(text).strip()
    if not text:
        return []
    lines: list[str] = []
    line = ""
    for token in _TOKEN_RE.findall(text):
        if token.isspace():
            if line:
                line += " "
            continue
        if not line:
            completed, line = _start_line(token, family, size, weight, max_width, spacing)
            lines.extend(completed)
            continue
        if _fits(line + token, family, size, weight, max_width, spacing):
            line += token
            continue
        if token[0] in _NO_LINE_START:
            lines.append((line + token).rstrip())
            line = ""
            continue
        stripped, moved = _trailing_open_punctuation(line)
        if stripped:
            lines.append(stripped)
        line = moved + token
    if line.strip():
        lines.append(line.rstrip())
    return lines
