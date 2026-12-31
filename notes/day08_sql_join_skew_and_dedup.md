# Day 8：SQL 核心查询与搜广推必考窗口函数（1/3）—— Join 倾斜与聚合去重

> [!NOTE]
> **今日学习目标**
> 1. 理解分布式 SQL（Hive / Spark SQL）中 **多表 Join 数据倾斜** 的底层原理与 3 大常见元凶。
> 2. 牢记解决 Join 数据倾斜的**工业界四板斧**（`NULL` 打散、Broadcast Join、拆表/加盐、先去重再 Join）。
> 3. 掌握亿级日志的 **4 大聚合去重技巧**（两阶段 `GROUP BY`、`CASE WHEN` 单遍漏斗、`ROW_NUMBER()` 整行去重、`APPROX_COUNT_DISTINCT`）。

---

## 一、多表 Join 数据倾斜四板斧

| 元凶 | 典型场景 | 工业界标准解法 |
| :--- | :--- | :--- |
| **海量 `NULL` / 空串 / `-1`** | 未登录游客 `user_id` 全为空 | `INNER JOIN` 提前过滤；`LEFT JOIN` 用 `CONCAT('null_', FLOOR(RAND()*100))` 随机打散 |
| **大小表 Join 未走广播** | 10 亿点击日志 `JOIN` 10 万商品维表 | 强制 `/*+ BROADCAST(b) */`（MapJoin），零 Shuffle 天然免疫倾斜 |
| **大表 Join 大表热点 Key** | 爆款商品 / 爬虫账号 | **拆表法**（热点走 Broadcast，非热点普通 Join 后 `UNION ALL`）或 **加盐扩容法（Salting）** |
| **右表存在重复主键** | 维表脏数据引发笛卡尔积爆炸 | Join 前先对右表按关联键 `GROUP BY` 去重或预聚合 |

---

## 二、SQL 聚合去重 4 大核心技巧

1. **两阶段 `GROUP BY` 代替 `COUNT(DISTINCT)`**：先按 `(dt, user_id)` 分布式去重，再在外层 `COUNT(*)`，避免单点 Reducer 倾斜 OOM。
2. **`CASE WHEN` 条件聚合去重**：一遍扫表同时算出曝光 PV/UV、点击 PV/UV（`COUNT(DISTINCT CASE WHEN is_click = 1 THEN user_id END)` 自动忽略 `NULL`）。
3. **`ROW_NUMBER() = 1` 整行去重**：按 `(user_id, item_id, ts)` 分组按 `log_id` 排序取第 1 条，精准剔除弱网重复上报。
4. **HyperLogLog 近似去重**：亿级大盘允许 1%~2% 误差时使用 `APPROX_COUNT_DISTINCT(user_id)`。

---

## 三、本地可运行演练脚本（零依赖 `sqlite3`）

完整可运行演练脚本见：[`04_sql_analytics/join_skew_and_dedup_demo.py`](../04_sql_analytics/join_skew_and_dedup_demo.py)

---
上一篇：[Day 7：Pandas 收尾验收（缺失值填充、低频 ID 截断、内存压缩与 15 维宽表）](day07_pandas_missing_oov_memory_15d.md) | 下一篇：[Day 9：SQL 6 大必考窗口函数](day09_sql_window_functions.md)
