# RecSys Python Engineering（搜广推 Python 工程底座）

面向**搜索 / 广告 / 推荐（搜广推）**方向的 Python 高性能工程与数值计算实战仓库，覆盖从大文件流式日志处理到双塔召回向量检索的核心底层技能。

## 📂 目录结构

```text
recsys-python-engineering/
├── README.md
├── .gitignore
├── notes/                                         # 系统化学习笔记（Day 1 ~ Day 10）
│   ├── day01_comprehensions_and_generators.md     # 列表/字典推导式与生成器 yield 流式日志
│   ├── day02_collections_functools_typing.md      # collections、functools、类型注解与百万行 CSV
│   ├── day03_numpy_memory_broadcasting_axis.md    # ndarray 内存布局、切片视图、广播与轴向聚合
│   ├── day04_numpy_cosine_topk_retrieval.md       # 双塔余弦相似度矩阵与 Top-K 检索
│   ├── day05_pandas_merge_groupby_pivot.md        # Pandas merge/groupby/agg/pivot_table 交互表聚合
│   ├── day06_pandas_time_window_features.md       # Pandas 时间滑窗：1d/7d/30d CTR 与品类偏好特征
│   ├── day07_pandas_missing_oov_memory_15d.md     # 缺失值填充、低频 ID 截断、内存压缩与 15 维特征宽表
│   ├── day08_sql_join_skew_and_dedup.md           # SQL 多表 Join 数据倾斜与聚合去重技巧
│   ├── day09_sql_window_functions.md              # SQL 6 大必考窗口函数（ROW_NUMBER/RANK/LAG/LEAD/SUM OVER）
│   └── day10_sql_classic_three_problems.md        # SQL 收尾验收：大厂三大母题 + Session 切分 + 10 题清单
├── 01_streaming_log_pipeline/                     # 模块一：流式日志管道与百万行 CSV 统计
│   ├── log_pipeline_demo.py                       # 生成器管道流式解析日志（支持 .log / .gz）
│   ├── make_data.py                               # 百万行点击日志 CSV 测试数据生成器
│   └── find_vip.py                                # 流式统计高活用户（带耗时与峰值内存监控）
├── 02_numpy_vector_retrieval/                     # 模块二：NumPy 向量化与双塔相似度检索
│   ├── stable_softmax.py                          # 数值稳定 Softmax & LogSumExp 验证
│   └── cosine_topk_retrieval.py                   # 1000×10000 批量余弦相似度 & argpartition Top-20 检索
├── 03_pandas_log_analytics/                       # 模块三：Pandas 用户行为日志清洗与滑窗统计
│   ├── interaction_aggregation.py                 # merge / groupby / agg / transform / pivot_table 实战
│   ├── time_window_features.py                    # 1d/7d/30d 防穿越时间滑窗 CTR & 品类偏好特征
│   └── ecommerce_15d_features.py                  # 收尾验收：10 万行电商样本 15 维特征宽表与内存压缩
└── 04_sql_analytics/                              # 模块四：SQL 核心查询与搜广推必考窗口函数
    ├── join_skew_and_dedup_demo.py                # SQLite 演练：防笛卡尔积 Join、两阶段去重与单遍漏斗
    ├── window_functions_demo.py                   # SQLite 演练：6 大必考窗口函数与防穿越滑窗
    └── classic_three_problems.py                  # 收尾验收：留存率、最大连续活跃天数、点击序列拼接与 Session 切分
```

## 🗓️ 学习路线与核心内容

| 天数 | 主题 | 核心知识点 | 实战代码 | 笔记 |
| :--- | :--- | :--- | :--- | :--- |
| **Day 1** | 推导式与生成器流式日志 | 列表/字典推导式、`yield` 惰性求值、`yield from`、生成器管道 | [`log_pipeline_demo.py`](01_streaming_log_pipeline/log_pipeline_demo.py) | [Day 1 笔记](notes/day01_comprehensions_and_generators.md) |
| **Day 2** | 标准库高效聚合与类型注解 | `Counter`、`defaultdict`、`@lru_cache`、`partial`、`@wraps`、Python 3.10+ 类型注解 | [`make_data.py`](01_streaming_log_pipeline/make_data.py) / [`find_vip.py`](01_streaming_log_pipeline/find_vip.py) | [Day 2 笔记](notes/day02_collections_functools_typing.md) |
| **Day 3** | NumPy 核心机制与数值稳定 | `ndarray` 内存布局与 `strides`、View vs Copy、Broadcasting、`axis` + `keepdims`、数值稳定 Softmax | [`stable_softmax.py`](02_numpy_vector_retrieval/stable_softmax.py) | [Day 3 笔记](notes/day03_numpy_memory_broadcasting_axis.md) |
| **Day 4** | 双塔召回向量检索实战 | 无 `for` 循环批量余弦相似度、`argpartition` 线性 Top-K、`take_along_axis`、分批防 OOM | [`cosine_topk_retrieval.py`](02_numpy_vector_retrieval/cosine_topk_retrieval.py) | [Day 4 笔记](notes/day04_numpy_cosine_topk_retrieval.md) |
| **Day 5** | Pandas 交互表聚合（1/3） | `merge(validate="m:1")`、`groupby` 命名 `agg`、`transform`、`pivot_table` 交互矩阵 | [`interaction_aggregation.py`](03_pandas_log_analytics/interaction_aggregation.py) | [Day 5 笔记](notes/day05_pandas_merge_groupby_pivot.md) |
| **Day 6** | Pandas 时间滑窗特征（2/3） | `rolling(closed="left")` 防穿越、贝叶斯平滑 CTR、1d/7d/30d 品类偏好与防错位三步曲 | [`time_window_features.py`](03_pandas_log_analytics/time_window_features.py) | [Day 6 笔记](notes/day06_pandas_time_window_features.md) |
| **Day 7** | Pandas 收尾验收（3/3） | 缺失值分治填充、低频 ID 截断 (`<UNK>`)、内存压缩、15 维电商特征宽表 | [`ecommerce_15d_features.py`](03_pandas_log_analytics/ecommerce_15d_features.py) | [Day 7 笔记](notes/day07_pandas_missing_oov_memory_15d.md) |
| **Day 8** | SQL Join 倾斜与去重（1/3） | Join 数据倾斜四板斧、两阶段 `GROUP BY`、`CASE WHEN` 漏斗、`ROW_NUMBER()` 去重 | [`join_skew_and_dedup_demo.py`](04_sql_analytics/join_skew_and_dedup_demo.py) | [Day 8 笔记](notes/day08_sql_join_skew_and_dedup.md) |
| **Day 9** | SQL 必考窗口函数（2/3） | `ROW_NUMBER` / `RANK` / `DENSE_RANK`、`LAG` / `LEAD`、`SUM OVER` 与 `ROWS` 防穿越滑窗 | [`window_functions_demo.py`](04_sql_analytics/window_functions_demo.py) | [Day 9 笔记](notes/day09_sql_window_functions.md) |
| **Day 10** | SQL 收尾验收（3/3） | 大厂三大母题（留存率 / 最大连续活跃天数 / 点击序列保序拼接）+ Session 切分 + 10 题清单 | [`classic_three_problems.py`](04_sql_analytics/classic_three_problems.py) | [Day 10 笔记](notes/day10_sql_classic_three_problems.md) |

## 🚀 快速运行

环境要求：Python 3.10+、`numpy`、`pandas`

```bash
# 1. 运行 Day 1 流式日志管道示例
python3 01_streaming_log_pipeline/log_pipeline_demo.py

# 2. 运行 Day 2 百万行 CSV 点击日志生成 & 流式高活用户统计
python3 01_streaming_log_pipeline/make_data.py
python3 01_streaming_log_pipeline/find_vip.py

# 3. 运行 Day 3 数值稳定 Softmax 极端用例测试
python3 02_numpy_vector_retrieval/stable_softmax.py

# 4. 运行 Day 4 双塔召回 1000×10000 Top-20 检索与性能对比
python3 02_numpy_vector_retrieval/cosine_topk_retrieval.py

# 5. 运行 Day 5 Pandas 用户-物品交互表聚合实战
python3 03_pandas_log_analytics/interaction_aggregation.py

# 6. 运行 Day 6 Pandas 防穿越时间滑窗特征实战
python3 03_pandas_log_analytics/time_window_features.py

# 7. 运行 Day 7 Pandas 收尾验收：10 万行电商样本 15 维特征宽表与内存压缩
python3 03_pandas_log_analytics/ecommerce_15d_features.py

# 8. 运行 Day 8 SQL Join 防笛卡尔积与聚合去重演练（内置 sqlite3，零依赖）
python3 04_sql_analytics/join_skew_and_dedup_demo.py

# 9. 运行 Day 9 SQL 6 大必考窗口函数演练（内置 sqlite3，零依赖）
python3 04_sql_analytics/window_functions_demo.py

# 10. 运行 Day 10 SQL 收尾验收：大厂三大母题 + Session 切分（内置 sqlite3，零依赖）
python3 04_sql_analytics/classic_three_problems.py
```
