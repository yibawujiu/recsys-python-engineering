"""Day 2 验收 Step 2：流式读取百万行 CSV 点击日志并统计高活用户。"""

from __future__ import annotations

import csv
import time
import tracemalloc
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from functools import lru_cache, partial, wraps
from pathlib import Path
from typing import NamedTuple

DEFAULT_CSV = Path(__file__).parent / "clicks_1m.csv"


class Ticket(NamedTuple):
    day: str
    user: str
    page: str
    action: str


def monitor(func):
    """性能监控装饰器：统计耗时与 Python 峰值内存。"""

    @wraps(func)
    def wrapper(*args, **kwargs):
        tracemalloc.start()
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            cost = time.perf_counter() - start
            _, peak_bytes = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            print(
                f"⏱️ [{func.__name__}] 耗时: {cost:.2f}s | "
                f"🧠 峰值内存: {peak_bytes / 1024 / 1024:.2f} MB"
            )

    return wrapper


@lru_cache(maxsize=65_536)
def get_day(ts: str) -> str:
    return ts[:10]


open_csv = partial(open, mode="r", encoding="utf-8", newline="")


def read_tickets(csv_path: Path) -> Iterator[Ticket]:
    """逐行 yield Ticket，保持 O(1) 流式读取内存。"""
    with open_csv(csv_path) as f:
        reader = csv.reader(f)
        next(reader, None)  # 跳过表头
        for row in reader:
            if len(row) != 4:
                continue
            ts, user, page, action = row
            yield Ticket(day=get_day(ts), user=user, page=page, action=action)


@monitor
def count_vips(
    tickets: Iterable[Ticket],
    *,
    top_n: int = 5,
    min_clicks: int = 3000,
    min_days: int = 10,
) -> tuple[list[tuple[str, int]], list[tuple[str, int, int]]]:
    click_board: Counter[str] = Counter()
    day_cabinet: defaultdict[str, set[str]] = defaultdict(set)

    for ticket in tickets:
        if ticket.action != "click":
            continue
        click_board[ticket.user] += 1
        day_cabinet[ticket.user].add(ticket.day)

    top_users = click_board.most_common(top_n)
    super_vips = [
        (user, count, len(day_cabinet[user]))
        for user, count in click_board.items()
        if count >= min_clicks and len(day_cabinet[user]) >= min_days
    ]
    super_vips.sort(key=lambda item: item[1], reverse=True)
    return top_users, super_vips


def main() -> None:
    if not DEFAULT_CSV.exists():
        raise FileNotFoundError(f"请先运行 make_data.py 生成 {DEFAULT_CSV}")

    ticket_stream = read_tickets(DEFAULT_CSV)
    top_users, super_vips = count_vips(
        ticket_stream, top_n=5, min_clicks=3000, min_days=10
    )

    print("\n🏆 点击量 Top 5 用户：")
    for rank, (user, count) in enumerate(top_users, 1):
        print(f"  第 {rank} 名: {user:<10} | {count:,} 次点击")

    print(f"\n🌟 高活超级 VIP（≥3000次 且 ≥10天）共 {len(super_vips)} 位，前 5 位：")
    for user, count, days in super_vips[:5]:
        print(f"  {user:<10} | {count:,} 次点击 | 活跃 {days} 天")

    print(f"\n📝 get_day 缓存战绩：{get_day.cache_info()}")


if __name__ == "__main__":
    main()
