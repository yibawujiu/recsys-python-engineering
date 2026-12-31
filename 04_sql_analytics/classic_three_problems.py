"""Day 10 收尾验收：零依赖 sqlite3 实测大厂必考三道 SQL 母题 + Session 切分。

包含：
1. 新增用户次日 / 7日留存率（MIN(dt) OVER + 零 JOIN）
2. 每个用户的最大连续活跃天数（dt - ROW_NUMBER() 差值恒定法）
3. 每个用户最近 N 次点击序列保序拼接（ROW_NUMBER DESC 截断 + 正时间序拼接）
4. 加餐：基于 LAG + SUM OVER 的用户行为 Session 切分（间隔 > 30 分钟新会话）
"""

from __future__ import annotations

import sqlite3


def setup_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE user_login (
            user_id TEXT,
            dt TEXT
        );
        INSERT INTO user_login VALUES
            -- u1: 12-01 首登；连续3天(12-01~03) + 断档 + 连续2天(12-06~07) + 第8天(12-08) -> 次日留存✅ 7日留存✅ 最大连续3天
            ('u1', '2026-12-01'),
            ('u1', '2026-12-01'),  -- 同一天重复登录，检验先去重！
            ('u1', '2026-12-02'),
            ('u1', '2026-12-03'),
            ('u1', '2026-12-06'),
            ('u1', '2026-12-07'),
            ('u1', '2026-12-08'),
            -- u2: 12-01 首登；次日未登，12-08 回来 -> 次日留存❌ 7日留存✅ 最大连续1天
            ('u2', '2026-12-01'),
            ('u2', '2026-12-08'),
            -- u3: 12-02 首登；连续4天(12-02~05) -> 次日留存✅ 7日留存❌ 最大连续4天
            ('u3', '2026-12-02'),
            ('u3', '2026-12-03'),
            ('u3', '2026-12-04'),
            ('u3', '2026-12-05');

        CREATE TABLE user_clicks (
            user_id TEXT,
            item_id TEXT,
            ts_sec INT
        );
        INSERT INTO user_clicks VALUES
            ('u1', 'i1', 100),
            ('u1', 'i2', 200),
            ('u1', 'i3', 2500),  -- 与 200 间隔 2300s > 1800s -> 新 Session!
            ('u1', 'i4', 2800),
            ('u1', 'i5', 3000),
            ('u1', 'i6', 5000),  -- 与 3000 间隔 2000s > 1800s -> 第3个 Session!
            ('u2', 'a1', 50),
            ('u2', 'a2', 120);
        """
    )
    return conn


def main() -> None:
    conn = setup_db()
    cur = conn.cursor()

    # ============================================================
    # 母题 1：新增用户次日 / 7日留存率（SQLite 用 julianday 算天数差）
    # ============================================================
    ret_rows = cur.execute(
        """
        WITH dedup_login AS (
            SELECT DISTINCT user_id, dt
            FROM user_login
        ),
        with_first AS (
            SELECT
                user_id, dt,
                MIN(dt) OVER (PARTITION BY user_id) AS first_dt
            FROM dedup_login
        )
        SELECT
            first_dt,
            COUNT(DISTINCT user_id) AS new_users,
            ROUND(
                COUNT(DISTINCT CASE WHEN CAST(julianday(dt) - julianday(first_dt) AS INT) = 1 THEN user_id END) * 1.0
                / COUNT(DISTINCT user_id), 4
            ) AS day1_ret,
            ROUND(
                COUNT(DISTINCT CASE WHEN CAST(julianday(dt) - julianday(first_dt) AS INT) = 7 THEN user_id END) * 1.0
                / COUNT(DISTINCT user_id), 4
            ) AS day7_ret
        FROM with_first
        GROUP BY first_dt
        ORDER BY first_dt;
        """
    ).fetchall()

    ret_map = {r["first_dt"]: (r["new_users"], r["day1_ret"], r["day7_ret"]) for r in ret_rows}
    assert ret_map == {
        "2026-12-01": (2, 0.5, 1.0),  # u1/u2 新增：次日仅u1(50%)，7日u1&u2都在(100%)
        "2026-12-02": (1, 1.0, 0.0),  # u3 新增：次日留存(100%)，7日未留存(0%)
    }
    print("✅ 母题 1（次日/7日留存率）校验通过：", ret_map)

    # ============================================================
    # 母题 2：每个用户的最大连续活跃天数（日期减行号，连续必同组！）
    # ============================================================
    streak_rows = cur.execute(
        """
        WITH dedup_login AS (
            SELECT DISTINCT user_id, dt
            FROM user_login
        ),
        with_grp AS (
            SELECT
                user_id, dt,
                date(
                    dt,
                    '-' || ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY dt) || ' days'
                ) AS grp
            FROM dedup_login
        ),
        streaks AS (
            SELECT user_id, grp, COUNT(*) AS streak_days
            FROM with_grp
            GROUP BY user_id, grp
        )
        SELECT user_id, MAX(streak_days) AS max_days
        FROM streaks
        GROUP BY user_id
        ORDER BY user_id;
        """
    ).fetchall()

    streak_map = {r["user_id"]: r["max_days"] for r in streak_rows}
    assert streak_map == {"u1": 3, "u2": 1, "u3": 4}
    print("✅ 母题 2（最大连续活跃天数）校验通过：", streak_map)

    # ============================================================
    # 母题 3：每个用户最近 3 次点击序列保序拼接（从早到晚）
    # ============================================================
    seq_rows = cur.execute(
        """
        WITH recent_3 AS (
            SELECT
                user_id, item_id, ts_sec,
                ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY ts_sec DESC) AS rn
            FROM user_clicks
        ),
        ordered_recent AS (
            SELECT user_id, item_id, ts_sec
            FROM recent_3
            WHERE rn <= 3
            ORDER BY user_id, ts_sec ASC
        )
        SELECT user_id, GROUP_CONCAT(item_id, ',') AS recent_3_seq
        FROM ordered_recent
        GROUP BY user_id
        ORDER BY user_id;
        """
    ).fetchall()

    seq_map = {r["user_id"]: r["recent_3_seq"] for r in seq_rows}
    assert seq_map == {"u1": "i4,i5,i6", "u2": "a1,a2"}
    print("✅ 母题 3（最近 3 次点击保序拼接）校验通过：", seq_map)

    # ============================================================
    # 加餐真题 9：用户行为 Session 切分（间隔 > 1800s 切新会话）
    # ============================================================
    sess_rows = cur.execute(
        """
        WITH with_flag AS (
            SELECT
                user_id, item_id, ts_sec,
                CASE
                    WHEN LAG(ts_sec, 1) OVER (PARTITION BY user_id ORDER BY ts_sec) IS NULL
                      OR ts_sec - LAG(ts_sec, 1) OVER (PARTITION BY user_id ORDER BY ts_sec) > 1800
                    THEN 1 ELSE 0
                END AS is_new_sess
            FROM user_clicks
            WHERE user_id = 'u1'
        )
        SELECT
            item_id, ts_sec,
            SUM(is_new_sess) OVER (
                PARTITION BY user_id ORDER BY ts_sec
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
            ) AS session_id
        FROM with_flag
        ORDER BY ts_sec;
        """
    ).fetchall()

    sess_ids = [r["session_id"] for r in sess_rows]
    assert sess_ids == [1, 1, 2, 2, 2, 3], f"Session 切分错误: {sess_ids}"
    print("✅ 加餐真题（Session 切分）校验通过：", [(r["item_id"], r["session_id"]) for r in sess_rows])
    print("\n🎉 Day 10 三大母题 + Session 切分全部实测通过！")


if __name__ == "__main__":
    main()
