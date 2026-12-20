#!/usr/bin/env python3
"""每日简报入口：实现按职责拆在同目录的 daily_report 包。

usage:
  collect  抓取各源，写出待总结的 raw-YYYY-MM-DD.json（默认系统临时目录，或 --stdout）
  render   校验 JSON，渲染科技感 PNG（默认输出到 output/）或 Markdown
"""

from __future__ import annotations

import asyncio

from daily_report import main

if __name__ == "__main__":
    asyncio.run(main())
