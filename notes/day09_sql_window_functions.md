# Day 9：SQL 核心查询与搜广推必考窗口函数（2/3）—— 6 大核心窗口函数

> [!NOTE]
> **今日学习目标**
> 1. 彻底分清 **窗口函数 vs `GROUP BY`**（保留原表每一行，等价于 Pandas `transform`）。
> 2. 掌握 **`ROW_NUMBER` / `RANK` / `DENSE_RANK`** 区别与分组 Top-N 模板。
> 3. 掌握 **`LAG` / `LEAD`** 构造相邻间隔（Session 切分）与序列推荐 `next_item` 标签。
> 4. 掌握 **`SUM() OVER` + `ROWS BETWEEN`** 构造防穿越历史滑窗特征，分清 **`ROWS` vs `RANGE`** 坑。

---

## 一、一页速记总表

| 窗口函数 | 一句话作用 | 对应 Pandas | 搜广推高频场景 |
| :--- | :--- | :--- | :--- |
| `ROW_NUMBER()` | `1, 2, 3, 4` 绝不并列 | `cumcount() + 1` | 分组 Top-K、弱网重复日志去重 |
| `RANK()` | `1, 2, 2, 4` 并列跳号 | `rank(method="min")` | 榜单排名 |
| `DENSE_RANK()` | `1, 2, 2, 3` 并列不跳号 | `rank(method="dense")` | 每组第 N 高指标值 |
| `LAG(col, 1)` | 取**上一行** | `groupby().shift(1)` | 相邻点击间隔、Session 切分 |
| `LEAD(col, 1)` | 取**下一行** | `groupby().shift(-1)` | 序列推荐造 `next_item` 标签 |
| `SUM() OVER` | 累计/滑窗求和 | `groupby().rolling()` | 累计 GMV、防穿越滑窗点击数 |

---

## 二、两大必背语法避坑

> [!WARNING]
> 1. **窗口函数不能直接写在 `WHERE` 里**：必须套一层 `WITH ... AS`（CTE）或子查询，再在外层过滤（如 `WHERE rn <= 3`）。
> 2. **`ROWS` vs `RANGE` 隐藏坑**：省略 `ROWS BETWEEN` 时默认按 `RANGE` 计算，相同时间戳会被打包累加；严格按行滑窗请显式写 `ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING`。

---

## 三、本地可运行演练脚本（零依赖 `sqlite3`）

完整演练脚本见：[`04_sql_analytics/window_functions_demo.py`](../04_sql_analytics/window_functions_demo.py)

---
上一篇：[Day 8：SQL 多表 Join 数据倾斜与聚合去重技巧](day08_sql_join_skew_and_dedup.md) | 下一篇：[Day 10：SQL 收尾验收（大厂三大母题 + 10 题清单）](day10_sql_classic_three_problems.md)
