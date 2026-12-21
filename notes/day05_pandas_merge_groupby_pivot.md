# Day 5：Pandas 海量用户行为日志清洗与滑窗统计（1/3）—— 交互表聚合

> [!NOTE]
> **今日学习目标**
> 1. 熟练运用 `pd.merge()` 拼接多张业务表（行为日志 + 物品表 + 用户表），掌握 **`validate="m:1"`** 防笛卡尔积爆炸。
> 2. 熟练运用 `groupby` + **命名聚合 (`agg`)** 高效计算用户/物品侧统计特征，区分 **`agg` vs `transform`**。
> 3. 掌握 `pd.pivot_table()` 将细长行为流水表转为**用户 × 类目/物品二维交互矩阵**，了解高基数防 OOM 边界。

---

## 一、`pd.merge()` —— 拼宽表（必带防爆炸安全带）

```python
import pandas as pd

df = pd.merge(
    events,
    items,
    on="item_id",       # 关联键（列名不同时用 left_on=..., right_on=...）
    how="left",         # 搜广推最常用 left：保留全部曝光/点击样本，缺失补 NaN
    validate="m:1",     # 强烈推荐！校验右表 item_id 必须唯一，防行数爆炸
)
```

> [!WARNING]
> 如果右表 `items` 中存在脏数据（重复的 `item_id`），普通 `merge` 会静默触发多对多膨胀，100 万行日志瞬间变 1000 万行！
> 养成习惯：**永远加 `validate="m:1"`（或 `1:1`）**，并在拼接后校验 `assert len(df) == len(events)`。

---

## 二、`groupby` + `agg` / `transform` —— 特征工程发动机

### 1. 现代命名聚合（Named Aggregation）

用 `新列名=("原列名", "内置聚合名")` 直接生成单层干净列名，告别难用的双层 MultiIndex：

```python
user_feats = (
    df.groupby("user_id", as_index=False)
    .agg(
        expose_cnt=("is_click", "count"),     # 曝光次数
        click_cnt=("is_click", "sum"),        # 点击次数
        avg_price=("price", "mean"),          # 平均价格
        cat_nunique=("category", "nunique"),  # 交互类目去重数
    )
)
user_feats["user_ctr"] = user_feats["click_cnt"] / user_feats["expose_cnt"]
```

### 2. `agg` vs `transform` 核心区别

| 对比维度 | `groupby().agg()` | `groupby().transform()` |
| :--- | :--- | :--- |
| **输出行数** | **压缩变少**（每组 1 行） | **与原表完全一致**（组内统计值自动广播回每行） |
| **典型场景** | 生成独立的用户特征表 / 物品特征表 | 直接在原样本表上新增一列特征，省去再 `merge` 回去 |

```python
df["item_ctr"] = df.groupby("item_id")["is_click"].transform("mean")
```

---

## 三、`pivot_table()` —— 生成用户 × 类目/物品交互矩阵

```python
user_cat_matrix = pd.pivot_table(
    df,
    index="user_id",      # 行索引
    columns="category",   # 列索引
    values="is_click",    # 聚合的目标列
    aggfunc="sum",        # 聚合方式（sum / count / mean）
    fill_value=0,         # 无交互记录补 0（默认 NaN）
)
```

> [!WARNING]
> `pivot_table` 生成的是**稠密矩阵**！按几十个类目透视很轻松；若直接对几十万商品 `item_id` 透视会撑爆内存，高基数场景应改用 `scipy.sparse.csr_matrix` 稀疏矩阵。

---

## 四、日志清洗与布尔掩码过滤高频操作

在做聚合前，通常要先对宽表做一轮清洗过滤：

```python
valid_mask = (
    merged["event_type"].isin(["click", "purchase"])  # 白名单事件
    & merged["dwell_ms"].notna()                      # 非空校验
    & (merged["dwell_ms"] >= 0)                       # 剔除负数脏数据
)
clean_logs = merged.loc[valid_mask].reset_index(drop=True)  # 复制并重排连续索引

# 清洗保留率审计
print(f"有效日志: {valid_mask.sum():,} / {len(merged):,} ({valid_mask.mean():.2%})")
```

> [!WARNING]
> 1. 整列逻辑运算必须用 **`&` / `|` / `~`**（不能用 `and` / `or` / `not`）。
> 2. 带比较符的条件（如 `(merged["dwell_ms"] >= 0)`）必须加括号，因为 `&` 优先级高于 `>=`。
> 3. 过滤后务必 `.copy()` 或 `.reset_index(drop=True)`，防止后续改列触发 `SettingWithCopyWarning`。

### 高频日志清洗 6 大延伸操作

| 操作 | 作用 | 典型代码 |
| :--- | :--- | :--- |
| **`~` 取反过滤** | 排除爬虫/测试账号等黑名单 | `~df["user_id"].str.startswith("test_", na=False)` |
| **`.between()`** | 更清爽的数值区间筛选 | `df["dwell_ms"].between(0, 3_600_000)` |
| **`.clip()`** | **异常值截断**（不删正样本，仅封顶/保底） | `df["dwell_ms"].clip(lower=0, upper=300_000)` |
| **`.drop_duplicates()`** | 防止弱网重试导致的重复上报 | `df.drop_duplicates(subset=["user_id", "item_id", "ts"], keep="first")` |
| **`.fillna()`** | 缺失值填充（尽量不轻易 `dropna` 丢样本） | `df.fillna({"category": "unknown", "dwell_ms": 0})` |
| **`.query()` / `np.where()`** | SQL 风格筛选 / 向量化 0-1 打标 | `df.query("dwell_ms >= 0")` / `np.where(df["dwell_ms"] >= 3000, 1, 0)` |

---

## 五、完整可运行实战与避坑速记

完整代码见：[`03_pandas_log_analytics/interaction_aggregation.py`](../03_pandas_log_analytics/interaction_aggregation.py)

> [!TIP]
> **本节 4 条避坑速记**
> 1. `merge` 必加 `validate="m:1"`，杜绝静默笛卡尔积爆炸。
> 2. `groupby` 默认丢弃 `NaN` 组，需保留缺失组请加 `dropna=False`。
> 3. `agg` 优先用内置字符串（`"sum"`, `"mean"`, `"nunique"`），避免大数据量上写慢 `lambda`。
> 4. 高基数列慎用 `pivot_table`，列数过大时改用稀疏矩阵。

---
上一篇：[Day 4：NumPy 向量化矩阵运算与双塔余弦相似度 Top-K 检索实战](day04_numpy_cosine_topk_retrieval.md) | 下一篇：[Day 6：Pandas 时间滑窗（1d/7d/30d CTR 与品类偏好特征）](day06_pandas_time_window_features.md)
