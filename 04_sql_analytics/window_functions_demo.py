"""Day 9 实战：使用内置 sqlite3 演练 6 大搜广推必考窗口函数。

覆盖：
1. ROW_NUMBER / RANK / DENSE_RANK 对比与每类目 Top-2 召回
2. LAG / LEAD 构造用户点击间隔与序列推荐 next_item 标签
3. SUM() OVER + ROWS BETWEEN 构造严格防数据穿越的历史滑窗特征
"""

from __future__ import annotations

import sqlite3


def setup_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE item_stats (
            category TEXT,
            item_id TEXT,
            clicks INT
        );
        INSERT INTO item_stats VALUES
            ('数码', 'i1', 100),
            ('数码', 'i2', 90),
            ('数码', 'i3', 90),
            ('数码', 'i4', 80),
            ('食品', 'f1', 50),
            ('食品', 'f2', 30);

        CREATE TABLE user_events (
            user_id TEXT,
            ts_sec INT,
            item_id TEXT,
            is_click INT
        );
        INSERT INTO user_events VALUES
            ('u1', 1000, 'i1', 1),
            ('u1', 1600, 'i2', 0),
            ('u1', 4000, 'i3', 1),  -- 与上一次间隔 2400s > 1800s (新 Session!)
            ('u1', 4300, 'i4', 1),
            ('u2', 2000, 'f1', 1);
        """
    )
    return conn


def main() -> None:
    conn = setup_db()
    cur = conn.cursor()

    # 1. 对比 ROW_NUMBER / RANK / DENSE_RANK
    ranks = cur.execute(
        """
        SELECT
            item_id, clicks,
            ROW_NUMBER() OVER (PARTITION BY category ORDER BY clicks DESC, item_id ASC) AS rn,
            RANK()       OVER (PARTITION BY category ORDER BY clicks DESC) AS rnk,
            DENSE_RANK() OVER (PARTITION BY category ORDER BY clicks DESC) AS drnk
        FROM item_stats
        WHERE category = '数码'
        ORDER BY rn;
        """
    ).fetchall()

    assert [(r["rn"], r["rnk"], r["drnk"]) for r in ranks] == [
        (1, 1, 1),
        (2, 2, 2),
        (3, 2, 2),
        (4, 4, 3),
    ]
    print("✅ 1) 三大排名函数对比（数码类目 100, 90, 90, 80）：")
    for r in ranks:
        print(f"  {r['item_id']} ({r['clicks']}次): rn={r['rn']}, rank={r['rnk']}, dense_rank={r['drnk']}")

    # 2. LAG / LEAD：算相邻间隔 + 序列推荐 next_item_id
    seq_rows = cur.execute(
        """
        SELECT
            user_id, ts_sec, item_id,
            ts_sec - LAG(ts_sec, 1) OVER (PARTITION BY user_id ORDER BY ts_sec) AS gap_sec,
            LEAD(item_id, 1, 'EOS') OVER (PARTITION BY user_id ORDER BY ts_sec) AS next_item
        FROM user_events
        WHERE user_id = 'u1'
        ORDER BY ts_sec;
        """
    ).fetchall()

    assert [r["gap_sec"] for r in seq_rows] == [None, 600, 2400, 300]
    assert [r["next_item"] for r in seq_rows] == ["i2", "i3", "i4", "EOS"]
    print("\n✅ 2) LAG/LEAD 序列特征 (u1)：")
    for r in seq_rows:
        print(f"  ts={r['ts_sec']} item={r['item_id']} | gap_sec={r['gap_sec']} | next_item={r['next_item']}")

    # 3. SUM() OVER + ROWS BETWEEN：严格防穿越的“最近 2 次历史曝光/点击数”（不含当前行）
    win_rows = cur.execute(
        """
        SELECT
            user_id, ts_sec, is_click,
            COUNT(*) OVER (
                PARTITION BY user_id ORDER BY ts_sec
                ROWS BETWEEN 2 PRECEDING AND 1 PRECEDING
            ) AS prev_2_exp,
            COALESCE(SUM(is_click) OVER (
                PARTITION BY user_id ORDER BY ts_sec
                ROWS BETWEEN 2 PRECEDING AND 1 PRECEDING
            ), 0) AS prev_2_clk
        FROM user_events
        WHERE user_id = 'u1'
        ORDER BY ts_sec;
        """
    ).fetchall()

    assert [(r["prev_2_exp"], r["prev_2_clk"]) for r in win_rows] == [
        (0, 0),  # 第1条无历史
        (1, 1),  # 看到 [1]
        (2, 1),  # 看到 [1, 0]
        (2, 1),  # 看到 [0, 1]（第1条滑出窗口！）
    ]
    print("\n✅ 3) SUM() OVER 防穿越近 2 次滑窗 (u1)：")
    for r in win_rows:
        print(f"  ts={r['ts_sec']} click={r['is_click']} | prev_2_exp={r['prev_2_exp']} | prev_2_clk={r['prev_2_clk']}")

    print("\n🎉 所有 6 大窗口函数校验全部通过！")


if __name__ == "__main__":
    main()
