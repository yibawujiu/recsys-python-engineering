"""Day 8 实战：使用 Python 内置 sqlite3 本地演练搜广推 SQL 聚合去重与防倾斜 Join 写法。"""

from __future__ import annotations

import sqlite3


def setup_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE items (
            item_id TEXT,
            category TEXT
        );
        -- 故意在 items 表中塞一条重复的 i1，演示 Join 前先去重防行数爆炸
        INSERT INTO items VALUES
            ('i1', '数码'),
            ('i1', '数码'),
            ('i2', '食品'),
            ('i3', '美妆');

        CREATE TABLE events (
            log_id INTEGER,
            dt TEXT,
            user_id TEXT,
            item_id TEXT,
            is_click INTEGER,
            ts TEXT
        );
        INSERT INTO events VALUES
            (1, '2026-12-30', 'u1', 'i1', 1, '10:00:01'),
            (2, '2026-12-30', 'u1', 'i1', 1, '10:00:01'),  -- 弱网重复上报
            (3, '2026-12-30', 'u1', 'i2', 0, '10:01:00'),
            (4, '2026-12-30', 'u2', 'i1', 0, '10:02:00'),
            (5, '2026-12-30', 'u2', 'i3', 1, '10:03:00'),
            (6, '2026-12-30', NULL, 'i2', 0, '10:04:00'),  -- 未登录游客 NULL
            (7, '2026-12-31', 'u1', 'i3', 1, '09:00:00'),
            (8, '2026-12-31', 'u3', 'i1', 1, '09:05:00');
        """
    )
    return conn


def main() -> None:
    conn = setup_db()
    cur = conn.cursor()

    # 1. ROW_NUMBER() 整行去重（去除 log_id=2 的重复上报，保留最早一条）
    dedup_rows = cur.execute(
        """
        WITH dedup_events AS (
            SELECT *,
                   ROW_NUMBER() OVER (
                       PARTITION BY user_id, item_id, ts
                       ORDER BY log_id ASC
                   ) AS rn
            FROM events
        )
        SELECT log_id, dt, user_id, item_id, is_click, ts
        FROM dedup_events
        WHERE rn = 1
        ORDER BY log_id;
        """
    ).fetchall()
    assert len(dedup_rows) == 7, f"去重后应为 7 行，实际 {len(dedup_rows)}"
    print(f"✅ 1) ROW_NUMBER() 整行去重通过：8 行 -> {len(dedup_rows)} 行")

    # 2. 两阶段 GROUP BY 代替 COUNT(DISTINCT) 统计每日 UV（排除 NULL 游客）
    uv_rows = cur.execute(
        """
        SELECT dt, COUNT(*) AS uv
        FROM (
            SELECT dt, user_id
            FROM events
            WHERE user_id IS NOT NULL
            GROUP BY dt, user_id
        ) t
        GROUP BY dt
        ORDER BY dt;
        """
    ).fetchall()
    uv_map = {r["dt"]: r["uv"] for r in uv_rows}
    assert uv_map == {"2026-12-30": 2, "2026-12-31": 2}
    print(f"✅ 2) 两阶段 GROUP BY 每日 UV：{uv_map}")

    # 3. 右表先去重防笛卡尔积 + CASE WHEN 单遍扫表算完类目漏斗（曝光PV/点击PV/曝光UV/点击UV）
    funnel_rows = cur.execute(
        """
        WITH dedup_events AS (
            SELECT *
            FROM (
                SELECT *,
                       ROW_NUMBER() OVER (
                           PARTITION BY user_id, item_id, ts
                           ORDER BY log_id ASC
                       ) AS rn
                FROM events
            )
            WHERE rn = 1
        ),
        dedup_items AS (
            SELECT item_id, MAX(category) AS category
            FROM items
            GROUP BY item_id
        )
        SELECT
            b.category,
            COUNT(*) AS expose_pv,
            SUM(CASE WHEN a.is_click = 1 THEN 1 ELSE 0 END) AS click_pv,
            COUNT(DISTINCT a.user_id) AS expose_uv,
            COUNT(DISTINCT CASE WHEN a.is_click = 1 THEN a.user_id END) AS click_uv
        FROM dedup_events a
        LEFT JOIN dedup_items b
          ON a.item_id = b.item_id
        GROUP BY b.category
        ORDER BY expose_pv DESC;
        """
    ).fetchall()

    print("\n✅ 3) 右表去重 Join + CASE WHEN 单遍类目漏斗：")
    print(f"{'类目':<6} {'曝光PV':>6} {'点击PV':>6} {'曝光UV':>6} {'点击UV':>6}")
    for r in funnel_rows:
        print(
            f"{r['category']:<6} {r['expose_pv']:>6} {r['click_pv']:>6} "
            f"{r['expose_uv']:>6} {r['click_uv']:>6}"
        )

    funnel_map = {r["category"]: dict(r) for r in funnel_rows}
    # 数码(i1) 共3条去重曝光（u1点1, u2点0, u3点1），绝不会因为 items 重复 i1 变成 6 条！
    assert funnel_map["数码"]["expose_pv"] == 3
    assert funnel_map["数码"]["click_pv"] == 2
    assert funnel_map["数码"]["expose_uv"] == 3
    assert funnel_map["数码"]["click_uv"] == 2
    print("\n🎉 所有 SQL 聚合去重与防笛卡尔积校验全部通过！")


if __name__ == "__main__":
    main()
