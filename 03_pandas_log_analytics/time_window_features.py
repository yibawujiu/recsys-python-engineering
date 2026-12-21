"""Day 6 实战：利用时间戳排序与 rolling(closed="left") 构造用户近 1d/7d/30d CTR 与品类偏好特征。"""

from __future__ import annotations

import pandas as pd

PRIOR_CTR = 0.05
ALPHA = 10.0


def add_time_window_features(
    df: pd.DataFrame,
    prior_ctr: float = PRIOR_CTR,
    alpha: float = ALPHA,
) -> pd.DataFrame:
    """严格防数据穿越的时间滑窗特征构造（支持重复时间戳）。"""
    out = df.copy()
    out["ts"] = pd.to_datetime(out["ts"])

    # 1. 用户维度：近 1d / 7d / 30d 曝光、点击与贝叶斯平滑 CTR
    out = out.sort_values(["user_id", "ts"], kind="mergesort").reset_index(drop=True)
    for win, tag in [("1D", "1d"), ("7D", "7d"), ("30D", "30d")]:
        roll = out.groupby("user_id", sort=False).rolling(
            win, on="ts", closed="left"
        )["is_click"]
        exp_cnt = roll.count().fillna(0).to_numpy()
        clk_cnt = roll.sum().fillna(0).to_numpy()

        out[f"u_exp_{tag}"] = exp_cnt
        out[f"u_clk_{tag}"] = clk_cnt
        out[f"u_ctr_{tag}"] = ((clk_cnt + alpha * prior_ctr) / (exp_cnt + alpha)).round(4)

    # 2. 用户×品类维度：先按 [*分组键, "ts"] 重排，再用 sort=False + to_numpy() 防错位与防重复时间戳冲突
    out = out.sort_values(["user_id", "category", "ts"], kind="mergesort").reset_index(
        drop=True
    )
    for win, tag in [("7D", "7d"), ("30D", "30d")]:
        roll_cat = out.groupby(["user_id", "category"], sort=False).rolling(
            win, on="ts", closed="left"
        )["is_click"]
        cat_exp = roll_cat.count().fillna(0).to_numpy()
        cat_clk = roll_cat.sum().fillna(0).to_numpy()

        out[f"uc_clk_{tag}"] = cat_clk
        out[f"uc_ctr_{tag}"] = (
            (cat_clk + alpha * prior_ctr) / (cat_exp + alpha)
        ).round(4)
        out[f"uc_pref_{tag}"] = (cat_clk / (out[f"u_clk_{tag}"] + 1.0)).round(4)

    # 3. 还原按用户+时间排序
    return out.sort_values(["user_id", "ts"], kind="mergesort").reset_index(drop=True)


def main() -> None:
    raw = pd.DataFrame(
        {
            "user_id": ["u1", "u1", "u1", "u1", "u1", "u1", "u2", "u2"],
            "category": ["数码", "数码", "食品", "数码", "数码", "食品", "美妆", "美妆"],
            "is_click": [1, 0, 1, 1, 1, 0, 1, 1],
            "ts": [
                "2026-12-01 10:00:00",
                "2026-12-01 12:00:00",
                "2026-12-03 09:00:00",
                "2026-12-05 14:00:00",
                "2026-12-20 10:00:00",
                "2026-12-20 10:00:00",  # 同秒并发曝光：验证 closed="left" 互不穿越且不报错
                "2026-12-02 08:00:00",
                "2026-12-02 09:00:00",
            ],
        }
    )

    result = add_time_window_features(raw)
    u1 = result[result["user_id"] == "u1"].reset_index(drop=True)

    # 关键无穿越断言校验
    assert u1.loc[0, "u_exp_7d"] == 0 and u1.loc[0, "u_ctr_7d"] == PRIOR_CTR
    assert u1.loc[1, "u_exp_1d"] == 1 and u1.loc[1, "u_clk_1d"] == 1
    assert u1.loc[2, "u_exp_1d"] == 0 and u1.loc[2, "u_exp_7d"] == 2
    # 12-20 10:00 的两条同秒曝光都应看到 u_exp_7d == 0 且 u_exp_30d == 4（互不泄露）
    assert u1.loc[4, "u_exp_7d"] == 0 and u1.loc[4, "u_exp_30d"] == 4
    assert u1.loc[5, "u_exp_7d"] == 0 and u1.loc[5, "u_exp_30d"] == 4
    assert not result.isna().any().any(), "平滑特征不应包含任何 NaN！"

    cols = [
        "ts",
        "category",
        "is_click",
        "u_exp_1d",
        "u_exp_7d",
        "u_exp_30d",
        "u_ctr_7d",
        "uc_clk_30d",
        "uc_pref_30d",
    ]
    print("✅ 防数据穿越 & 重复时间戳校验全部通过！\n")
    print(u1[cols].to_string(index=False))


if __name__ == "__main__":
    main()
