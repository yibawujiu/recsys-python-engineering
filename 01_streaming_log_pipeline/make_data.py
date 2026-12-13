"""Day 2 验收 Step 1：生成 100 万行模拟点击日志 CSV。"""

from __future__ import annotations

import csv
import random
from pathlib import Path

DEFAULT_CSV = Path(__file__).parent / "clicks_1m.csv"


def make_fake_csv(filepath: Path = DEFAULT_CSV, total_rows: int = 1_000_000) -> None:
    """模拟二八定律流量：50 个超级高活用户 + 50,000 个普通用户。"""
    vips = [f"vip_{i:03d}" for i in range(50)]
    normals = [f"user_{i:05d}" for i in range(50_000)]
    days = [f"2026-12-{d:02d}" for d in range(1, 12)]
    pages = ["/home", "/search", "/product", "/cart", "/checkout"]

    rng = random.Random(42)
    with filepath.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "user_id", "page", "action"])

        batch: list[tuple[str, str, str, str]] = []
        for _ in range(total_rows):
            uid = rng.choice(vips) if rng.random() < 0.25 else rng.choice(normals)
            ts = f"{rng.choice(days)}T{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}:00Z"
            batch.append((ts, uid, rng.choice(pages), "click"))

            if len(batch) == 10_000:
                writer.writerows(batch)
                batch.clear()

        if batch:
            writer.writerows(batch)

    size_mb = filepath.stat().st_size / 1024 / 1024
    print(f"🎉 已生成 {total_rows:,} 行测试数据 -> {filepath} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    make_fake_csv()
