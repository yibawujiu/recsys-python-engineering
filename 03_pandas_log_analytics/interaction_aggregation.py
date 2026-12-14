"""Day 5 实战：使用 merge / groupby / agg / transform / pivot_table 聚合用户-物品交互表。"""

from __future__ import annotations

import pandas as pd


def build_interaction_features(
    events: pd.DataFrame, items: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """拼接行为日志与物品表，产出宽表、用户聚合特征表与用户×类目交互矩阵。"""
    # 1. merge 拼宽表，validate="m:1" 防止右表重复键导致笛卡尔积爆炸
    wide = pd.merge(events, items, on="item_id", how="left", validate="m:1")
    assert len(wide) == len(events), "merge 后行数发生变化，请检查右表主键唯一性！"

    # 2. groupby + 命名 agg：生成用户侧统计特征表
    user_stats = wide.groupby("user_id", as_index=False, dropna=False).agg(
        expose_cnt=("is_click", "count"),
        click_cnt=("is_click", "sum"),
        clicked_items=("item_id", "nunique"),
        avg_price=("price", "mean"),
    )
    user_stats["user_ctr"] = (
        user_stats["click_cnt"] / user_stats["expose_cnt"]
    ).round(3)

    # 3. transform：将物品全局点击率直接广播回填到宽表每一行
    wide["item_ctr"] = wide.groupby("item_id")["is_click"].transform("mean").round(3)

    # 4. pivot_table：将细长行为流水表翻转成 用户 × 类目 点击交互矩阵
    user_cat_matrix = pd.pivot_table(
        wide,
        index="user_id",
        columns="category",
        values="is_click",
        aggfunc="sum",
        fill_value=0,
    )
    return wide, user_stats, user_cat_matrix


def main() -> None:
    events = pd.DataFrame(
        {
            "user_id": ["u1", "u1", "u1", "u1", "u2", "u2", "u3"],
            "item_id": ["i1", "i1", "i2", "i3", "i2", "i3", "i1"],
            "is_click": [1, 0, 1, 1, 0, 1, 1],
            "price": [100, 100, 50, 200, 50, 200, 100],
        }
    )
    items = pd.DataFrame(
        {
            "item_id": ["i1", "i2", "i3"],
            "category": ["数码", "食品", "数码"],
        }
    )

    wide, user_stats, user_cat_matrix = build_interaction_features(events, items)

    print("=== 1) 用户聚合特征表 (groupby + agg) ===")
    print(user_stats.to_string(index=False))

    print("\n=== 2) 回填 item_ctr 后的行为宽表 (merge + transform) ===")
    print(wide[["user_id", "item_id", "category", "is_click", "item_ctr"]].to_string(index=False))

    print("\n=== 3) 用户 × 类目 点击交互矩阵 (pivot_table) ===")
    print(user_cat_matrix)


if __name__ == "__main__":
    main()
