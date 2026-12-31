# Day 10：SQL 核心查询与搜广推必考窗口函数（3/3）—— 大厂三大母题验收

> [!NOTE]
> **今日学习目标 & 收尾验收**
> 1. 彻底吃透大厂必考三道 SQL 母题：**次日/7日留存率**、**最大连续活跃天数**、**每个用户最近 N 次点击序列拼接**。
> 2. 掌握 Hive / Spark SQL 分布式环境下保序序列拼接（`SORT_ARRAY(COLLECT_LIST(STRUCT(ts, item_id)))`）。
> 3. 完成 **10 道 SQL 高频窗口函数真题** 盲写验收清单。

---

## 一、大厂三大母题破题口诀

| 母题 | 3 秒破题口诀 | 核心坑点 |
| :--- | :--- | :--- |
| **1. 次日/7日留存率** | `DISTINCT (user_id, dt)` → `MIN(dt) OVER` 找首日 → `DATEDIFF = 1 / 7` 条件计数 | 必须先去重；分清“新增留存” vs “活跃留存” |
| **2. 最大连续活跃天数** | **日期减行号，连续必同组**（`DATE_SUB(dt, rn)`）→ 分组计数再 `MAX` | 同一天登录多次必须先 `DISTINCT` 去重 |
| **3. 最近 N 次点击序列** | `ROW_NUMBER() DESC` 截前 N → 按 `ts ASC` 保序拼接 | Spark/Hive 中 `COLLECT_LIST` 不保序，需 `STRUCT(ts, item_id)` + `SORT_ARRAY` |

---

## 二、10 道 SQL 高频窗口函数真题自检清单

1. 新增用户次日 / 7 日留存率（`MIN(dt) OVER` + `DATEDIFF` + `CASE WHEN`）
2. 活跃用户次日留存率（去重表自连接 `LEFT JOIN`）
3. 每个用户的最大连续活跃天数（`DATE_SUB(dt, rn)`）
4. 找出连续活跃 ≥ 3 天的用户（`HAVING COUNT(*) >= 3` 或 `LEAD(dt, 2)`）
5. 每个用户最近 5 次点击序列拼接（`ROW_NUMBER() DESC` + 保序拼接）
6. 每个类目点击量 Top-3 商品（`ROW_NUMBER()`）
7. 每个类目点击率第 2 高的商品（`DENSE_RANK()`）
8. 弱网重复埋点整行去重保留最早一条（`ROW_NUMBER() = 1`）
9. **Session 切分**（间隔 > 30 分钟算新会话：`LAG(ts)` + `SUM(is_new_sess) OVER`）
10. 防数据穿越的近 5 次曝光历史点击数（`ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING`）

---

## 三、本地可运行验收脚本（零依赖 `sqlite3`）

完整三大母题 + Session 切分实测脚本见：[`04_sql_analytics/classic_three_problems.py`](../04_sql_analytics/classic_three_problems.py)

---
上一篇：[Day 9：SQL 6 大必考窗口函数](day09_sql_window_functions.md)
