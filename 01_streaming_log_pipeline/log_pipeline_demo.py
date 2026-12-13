"""Day 1 实战：使用生成器管道流式处理日志（支持普通文本与 .gz 压缩日志）。"""

from __future__ import annotations

import gzip
import re
import tempfile
from collections import Counter
from collections.abc import Iterable, Iterator
from itertools import islice
from pathlib import Path

LOG_RE = re.compile(
    r"^(?P<ts>\S+ \S+) (?P<level>\w+) (?P<path>\S+) status=(?P<status>\d+) latency=(?P<ms>\d+)ms$"
)


def open_files(paths: Iterable[Path]) -> Iterator[str]:
    """阶段 1：流式读取多个普通 .log 或 .gz 日志文件。"""
    for p in paths:
        opener = gzip.open if p.suffix == ".gz" else open
        with opener(p, "rt", encoding="utf-8", errors="replace") as f:
            yield from f


def filter_errors(lines: Iterable[str]) -> Iterator[str]:
    """阶段 2：先用廉价的字符串包含判断做粗过滤。"""
    for line in lines:
        if " ERROR " in line:
            yield line


def parse_logs(lines: Iterable[str]) -> Iterator[dict[str, str | int]]:
    """阶段 3：正则解析成结构化字典。"""
    for line in lines:
        if m := LOG_RE.match(line):
            record: dict[str, str | int] = m.groupdict()
            record["status"] = int(record["status"])
            record["ms"] = int(record["ms"])
            yield record


def main() -> None:
    sample_lines = [
        "2026-12-12 10:00:01 INFO /api/feed status=200 latency=45ms\n",
        "2026-12-12 10:00:02 ERROR /api/rec status=502 latency=842ms\n",
        "2026-12-12 10:00:03 ERROR /api/pay status=500 latency=620ms\n",
        "2026-12-12 10:00:04 ERROR /api/rec status=504 latency=910ms\n",
        "2026-12-12 10:00:05 ERROR /api/search status=500 latency=120ms\n",
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        plain_log = tmp / "app_1.log"
        gz_log = tmp / "app_2.log.gz"

        plain_log.write_text("".join(sample_lines), encoding="utf-8")
        with gzip.open(gz_log, "wt", encoding="utf-8") as f:
            f.writelines(sample_lines)

        log_files = sorted(tmp.glob("app_*.log*"))

        # 演示 islice 安全预览前 2 条解析结果
        preview_stream = parse_logs(filter_errors(open_files(log_files)))
        print("🔍 前 2 条 ERROR 预览（islice）：")
        for item in islice(preview_stream, 2):
            print(" ", item)

        # 正式流式统计：5xx 且耗时 >500ms 的 Top 接口
        records = parse_logs(filter_errors(open_files(log_files)))
        slow_5xx = (
            str(r["path"])
            for r in records
            if int(r["status"]) >= 500 and int(r["ms"]) > 500
        )
        top_bad_apis = Counter(slow_5xx).most_common(5)
        print("\n🚨 慢错误接口 (5xx & >500ms) Top 统计：", top_bad_apis)


if __name__ == "__main__":
    main()
