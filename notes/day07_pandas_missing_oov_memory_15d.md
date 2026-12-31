# Day 7：Pandas 海量用户行为日志清洗与滑窗统计（3/3）—— 收尾验收

> [!NOTE]
> **今日学习目标 & 收尾验收**
> 1. 掌握搜广推 3 类特征的**缺失值填充策略**（离散占位符、分组中位数 + `isna` 指示列、滑窗默认值）。
> 2. 掌握**长尾低频 ID 截断（`min_count` 过滤 → `<UNK>`）**，兼顾 Embedding 词表瘦身、防过拟合与冷启动。
> 3. 掌握通用 **Pandas 内存压缩（`downcast` + `float32` + `category`）**，轻松降低 60% ~ 85% 内存占用。
> 4. **收尾验收**：基于 10 万行电商行为样本端到端构造 **15 维用户侧 + 物品侧统计特征宽表**。

---

## 一、缺失值填充：按特征类型分治

| 特征类型 | 典型列 | 推荐填充方式 | 核心原因 |
| :--- | :--- | :--- | :--- |
| **离散/ID 类** | `category`, `brand`, `city` | 统一填 **`"__MISSING__"`** | “缺失本身也是一种信号”，单独作为类别让模型学习 |
| **连续数值类** | `price`, `dwell_ms` | 填**分组中位数**（兜底全局中位数）+ 新增 **`price_isna` (0/1)** | 均值易被极端高价拉偏；`isna` 标志位让模型识别“填充值” |
| **滑窗统计类** | `u_exp_7d`, `u_ctr_7d`, `gap_hours` | 计数填 `0`；CTR 用**贝叶斯平滑**；间隔填 `-1.0` | 语义清晰，冷启动不会误判为 0 小时刚点过 |

> [!WARNING]
> 正式建模时，中位数/均值必须**只在训练集上计算**，再用训练集算出的统计量去填充验证集与测试集，严防数据穿越。

---

## 二、长尾低频 ID 截断（`min_count` 过滤 → `<UNK>`）

将出现频次 `< min_count` 的冷门 ID 合并为 `"<UNK>"`，一举三得：**词表瘦身 + 防过拟合 + 提前训练好冷启动 `<UNK>` Embedding**。

```python
def truncate_rare_ids(series: pd.Series, min_count: int = 5, unk: str = "<UNK>") -> pd.Series:
    counts = series.value_counts()
    keep_ids = counts[counts >= min_count].index
    return series.where(series.isin(keep_ids), unk)
```

> [!TIP]
> 滑窗统计仍使用**原始 `user_id` / `item_id`**（避免把所有长尾用户的行为混在一起算 CTR），截断后的 `*_emb` 列专供模型 Embedding 查表。

---

## 三、Pandas 内存压缩（`downcast` + `float32` + `category`）

- 整数：`int64` → `pd.to_numeric(..., downcast="integer")`
- 浮点：`float64` → `float32`（不要降到 `float16` 以防精度丢失与溢出）
- 低基数字符串：`object` → `category`（唯一值比例 `< 50%`）

---

## 四、收尾验收：15 维电商用户侧 & 物品侧统计特征宽表

- **用户侧（8 维）**：`u_exp_1d`, `u_clk_1d`, `u_ctr_1d`, `u_exp_7d`, `u_clk_7d`, `u_ctr_7d`, `u_avg_dwell_7d`, `u_hours_since_last_clk`
- **物品侧（5 维）**：`i_exp_1d`, `i_clk_1d`, `i_ctr_1d`, `i_exp_7d`, `i_ctr_7d`
- **交叉 & 缺失信号（2 维）**：`uc_pref_7d`, `price_isna`

完整 10 万行端到端验收脚本见：[`03_pandas_log_analytics/ecommerce_15d_features.py`](../03_pandas_log_analytics/ecommerce_15d_features.py)

---
上一篇：[Day 6：Pandas 时间滑窗（1d/7d/30d CTR 与品类偏好特征）](day06_pandas_time_window_features.md) | 下一篇：[Day 8：SQL 多表 Join 数据倾斜与聚合去重技巧](day08_sql_join_skew_and_dedup.md)
