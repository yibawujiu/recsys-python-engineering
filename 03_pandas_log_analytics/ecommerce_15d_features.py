"""Day 7 收尾验收：基于 10 万行电商行为样本构造 15 维用户侧与物品侧统计特征宽表。

覆盖知识点：
1. 缺失值分治填充（离散占位符、按类目中位数填充 + isna 指示列）
2. 长尾低频 ID 截断（min_count 过滤 -> <UNK>）
3. 严格防数据穿越的多尺度时间滑窗（用户侧 8 维 + 物品侧 5 维 + 交叉/信号 2 维 = 15 维特征）
4. Pandas 通用内存压缩（downcast + float32 + category）
"""

from __future__ import annotations

import time
import numpy as np
import pandas as pd

FEATURE_15_COLS = [
    # 用户侧 8 维
    "u_exp_1d",
    "u_clk_1d",
    "u_ctr_1d",
    "u_exp_7d",
    "u_clk_7d",
    "u_ctr_7d",
    "u_avg_dwell_7d",
    "u_hours_since_last_clk",
    # 物品侧 5 维
    "i_exp_1d",
    "i_clk_1d",
    "i_ctr_1d",
    "i_exp_7d",
    "i_ctr_7d",
    # 交叉 & 缺失信号 2 维
    "uc_pref_7d",
    "price_isna",
]


def make_ecommerce_sample(num_rows: int = 100_000, seed: int = 42) -> pd.DataFrame:
    """构造含长尾 ID、缺失值、极端停留时长的电商行为样本。"""
    rng = np.random.default_rng(seed)

    # 模拟长尾分布：75% 流量集中在头部 2000 用户 / 1000 物品，25% 落在长尾冷门 ID
    head_users = np.array([f"u_head_{i:04d}" for i in range(2_000)])
    tail_users = np.array([f"u_tail_{i:05d}" for i in range(15_000)])
    head_items = np.array([f"i_head_{i:04d}" for i in range(1_000)])
    tail_items = np.array([f"i_tail_{i:05d}" for i in range(12_000)])

    u_is_head = rng.random(num_rows) < 0.75
    i_is_head = rng.random(num_rows) < 0.75
    user_ids = np.where(u_is_head, rng.choice(head_users, num_rows), rng.choice(tail_users, num_rows))
    item_ids = np.where(i_is_head, rng.choice(head_items, num_rows), rng.choice(tail_items, num_rows))

    categories = rng.choice(["数码", "服饰", "食品", "美妆", "家居", None], size=num_rows, p=[0.25, 0.25, 0.2, 0.15, 0.1, 0.05])
    prices = rng.uniform(19.9, 1999.0, size=num_rows).round(2)
    prices[rng.random(num_rows) < 0.08] = np.nan  # 注入 8% 缺失价格

    dwell_ms = rng.integers(-500, 600_000, size=num_rows).astype(float)
    dwell_ms[rng.random(num_rows) < 0.05] = np.nan  # 注入 5% 缺失停留时长

    # 随机分布在 15 天内（乱序）
    base_ts = np.datetime64("2026-12-01T00:00:00")
    offsets_sec = rng.integers(0, 15 * 24 * 3600, size=num_rows)
    ts = base_ts + offsets_sec.astype("timedelta64[s]")

    is_click = (rng.random(num_rows) < 0.08).astype(np.int64)

    return pd.DataFrame(
        {
            "user_id": user_ids,
            "item_id": item_ids,
            "category": categories,
            "price": prices,
            "dwell_ms": dwell_ms,
            "is_click": is_click,
            "ts": ts,
        }
    )


def truncate_rare_ids(
    series: pd.Series, min_count: int = 5, unk: str = "<UNK>"
) -> pd.Series:
    """将出现次数 < min_count 的长尾 ID 统一归入 <UNK> 桶。"""
    counts = series.value_counts()
    keep_ids = counts[counts >= min_count].index
    return series.where(series.isin(keep_ids), unk)


def reduce_mem_usage(df: pd.DataFrame, cat_threshold: float = 0.5) -> tuple[pd.DataFrame, float, float]:
    """自动压缩 DataFrame 内存：整数降级 + float64->float32 + 低基数文本转 category。"""
    before_mb = df.memory_usage(deep=True).sum() / 1024**2
    out = df.copy()

    for col in out.columns:
        dtype = out[col].dtype
        if pd.api.types.is_integer_dtype(dtype):
            out[col] = pd.to_numeric(out[col], downcast="integer")
        elif pd.api.types.is_float_dtype(dtype):
            out[col] = out[col].astype("float32")
        elif dtype == "object" or pd.api.types.is_string_dtype(dtype):
            if len(out) > 0 and out[col].nunique() / len(out) < cat_threshold:
                out[col] = out[col].astype("category")

    after_mb = out.memory_usage(deep=True).sum() / 1024**2
    return out, before_mb, after_mb


def build_15d_feature_table(
    raw_df: pd.DataFrame,
    prior_ctr: float = 0.08,
    alpha: float = 10.0,
    min_id_count: int = 5,
) -> pd.DataFrame:
    """端到端构造 15 维用户侧 & 物品侧防穿越统计特征宽表。"""
    df = raw_df.copy()
    df["ts"] = pd.to_datetime(df["ts"])

    # 1. 清洗与缺失值填充
    df["dwell_sec"] = df["dwell_ms"].clip(lower=0, upper=300_000).fillna(0.0) / 1000.0
    df["category"] = df["category"].fillna("__MISSING__")
    df["price_isna"] = df["price"].isna().astype("int8")  # [15] 缺失信号
    cat_med = df.groupby("category")["price"].transform("median")
    df["price"] = df["price"].fillna(cat_med).fillna(df["price"].median())

    # 2. 长尾低频 ID 截断（专门用于 Embedding 查表，原始 ID 保留给滑窗统计）
    df["user_id_emb"] = truncate_rare_ids(df["user_id"], min_count=min_id_count)
    df["item_id_emb"] = truncate_rare_ids(df["item_id"], min_count=min_id_count)

    # 3. 用户侧 8 维特征（严格 closed="left"）
    df = df.sort_values(["user_id", "ts"], kind="mergesort").reset_index(drop=True)
    for win, tag in [("1D", "1d"), ("7D", "7d")]:
        roll_u = df.groupby("user_id", sort=False).rolling(
            win, on="ts", closed="left"
        )["is_click"]
        u_exp = roll_u.count().fillna(0).to_numpy()
        u_clk = roll_u.sum().fillna(0).to_numpy()
        df[f"u_exp_{tag}"] = u_exp                                           # [1, 4]
        df[f"u_clk_{tag}"] = u_clk                                           # [2, 5]
        df[f"u_ctr_{tag}"] = (u_clk + alpha * prior_ctr) / (u_exp + alpha)   # [3, 6]

    roll_dwell = df.groupby("user_id", sort=False).rolling(
        "7D", on="ts", closed="left"
    )["dwell_sec"]
    df["u_avg_dwell_7d"] = roll_dwell.mean().fillna(0.0).to_numpy()          # [7]

    click_ts = df["ts"].where(df["is_click"] == 1)
    last_clk = (
        click_ts.groupby(df["user_id"], sort=False)
        .shift(1)
        .groupby(df["user_id"], sort=False)
        .ffill()
    )
    df["u_hours_since_last_clk"] = (
        (df["ts"] - last_clk).dt.total_seconds() / 3600.0
    ).fillna(-1.0)                                                           # [8]

    # 4. 物品侧 5 维特征
    df = df.sort_values(["item_id", "ts"], kind="mergesort").reset_index(drop=True)
    for win, tag in [("1D", "1d"), ("7D", "7d")]:
        roll_i = df.groupby("item_id", sort=False).rolling(
            win, on="ts", closed="left"
        )["is_click"]
        i_exp = roll_i.count().fillna(0).to_numpy()
        i_clk = roll_i.sum().fillna(0).to_numpy()
        df[f"i_exp_{tag}"] = i_exp                                           # [9, 12]
        if tag == "1d":
            df["i_clk_1d"] = i_clk                                           # [10]
        df[f"i_ctr_{tag}"] = (i_clk + alpha * prior_ctr) / (i_exp + alpha)   # [11, 13]

    # 5. 用户×品类交叉偏好（特征 14）
    df = df.sort_values(["user_id", "category", "ts"], kind="mergesort").reset_index(
        drop=True
    )
    roll_uc = df.groupby(["user_id", "category"], sort=False).rolling(
        "7D", on="ts", closed="left"
    )["is_click"]
    uc_clk_7d = roll_uc.sum().fillna(0).to_numpy()
    df["uc_pref_7d"] = uc_clk_7d / (df["u_clk_7d"] + 1.0)                    # [14]

    # 6. 还原按时间排序
    return df.sort_values(["ts", "user_id"], kind="mergesort").reset_index(drop=True)


def main() -> None:
    t0 = time.perf_counter()
    raw = make_ecommerce_sample(num_rows=100_000)
    wide = build_15d_feature_table(raw, min_id_count=5)
    compressed, before_mb, after_mb = reduce_mem_usage(wide)
    elapsed = time.perf_counter() - t0

    # 验收断言
    assert len(FEATURE_15_COLS) == 15
    assert not compressed[FEATURE_15_COLS].isna().any().any(), "15 维特征中不应包含 NaN！"
    assert compressed["price"].notna().all(), "价格缺失值未填充完毕！"

    u_raw_n, u_emb_n = raw["user_id"].nunique(), compressed["user_id_emb"].nunique()
    i_raw_n, i_emb_n = raw["item_id"].nunique(), compressed["item_id_emb"].nunique()

    print(f"✅ 10 万行电商 15 维特征宽表构造完成！总耗时: {elapsed:.2f}s")
    print(f"✂️ 长尾截断 (min_count=5): 用户词表 {u_raw_n:,} -> {u_emb_n:,} | 物品词表 {i_raw_n:,} -> {i_emb_n:,}")
    print(f"📉 内存压缩: {before_mb:.2f} MB -> {after_mb:.2f} MB (节省 {(1 - after_mb / before_mb):.1%})")
    print("\n--- 15 维特征抽样预览（前 5 行）---")
    preview_cols = ["user_id_emb", "item_id_emb", "u_ctr_7d", "u_hours_since_last_clk", "i_ctr_7d", "uc_pref_7d", "price_isna"]
    print(compressed[preview_cols].head(5).to_string(index=False))


if __name__ == "__main__":
    main()
