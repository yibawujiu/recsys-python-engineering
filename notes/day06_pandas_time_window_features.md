# Day 6：Pandas 海量用户行为日志清洗与滑窗统计（2/3）—— 时间滑窗特征

> [!NOTE]
> **今日学习目标**
> 1. 彻底理解搜广推头号红线——**数据穿越（Data Leakage）**，掌握严格时间因果特征构造规范。
> 2. 吃透 `rolling("7D", on="ts", closed="left")` 的底层滑动过程，区分按时间滑窗与按行数滑窗。
> 3. 掌握**贝叶斯平滑 CTR**，一次性解决冷启动 `0/0 = NaN` 和小样本 `1/1 = 100%` 虚高问题。
> 4. 掌握多维度分组滑窗的**“防错位三步曲”**（`sort_values` + `sort=False` + `.to_numpy()`），构造**用户近 1 天/7 天/30 天 CTR 与品类偏好特征**。

---

## 一、头号红线：严防数据穿越（Data Leakage）

- ❌ **错误写法**：`df.groupby("user_id")["is_click"].transform("mean")` 会把未来行为及当前行自己的点击标签全部算进特征，导致线下 AUC 虚高、线上暴跌。
- ✅ **正确做法**：严格按时间升序排序，只统计**严格早于当前时刻 $t$** 的历史窗口 $[t - W, t)$ —— 核心是 **`closed="left"`**（左闭右开，既排除当前行，也排除同一毫秒/同批并发曝光）。

---

## 二、慢动作理解：`rolling("7D", on="ts", closed="left")`

| 行号 | 时间 `ts` | 当次 `is_click` | 近 `1D` 历史行 | 近 `7D` 历史行 | `u_exp_7d` / `u_clk_7d` |
| :---: | :--- | :---: | :--- | :--- | :---: |
| 0 | `12-01 10:00` | `1` | 空 | 空 | `0` / `0` |
| 1 | `12-01 12:00` | `0` | `{行0}` | `{行0}` | `1` / `1` |
| 2 | `12-03 09:00` | `1` | 空（超 1 天） | `{行0, 行1}` | `2` / `1` |
| 3 | `12-05 14:00` | `1` | 空 | `{行0, 行1, 行2}` | `3` / `2` |
| 4 | `12-20 10:00` | `1` | 空 | 空（隔 15 天过期，但 `30D` 仍在） | `0` / `0` |

---

## 三、贝叶斯平滑 CTR 与品类兴趣占比

### 1. 贝叶斯平滑 CTR（消灭 `0/0 = NaN` 与小样本 `1/1 = 100%` 虚高）
$$\text{CTR}_{\text{smooth}} = \frac{\text{click} + \alpha \cdot p_0}{\text{expose} + \alpha}$$
*(给每人起跑线预送 $\alpha=10$ 次虚拟曝光与 $\alpha \cdot p_0 = 0.5$ 次虚拟点击：冷启动退回大盘均值 `5.0%`，小样本理性拉低，大样本逼近真实点击率。)*

### 2. 品类兴趣浓度（比纯次数更能区分真爱粉 vs 大水牛）
$$\text{uc\_pref\_7d} = \frac{\text{用户近 7 天点该品类的次数}}{\text{用户近 7 天总点击次数} + 1}$$

---

## 四、防错位三步曲（多列分组滑窗避坑）

> [!WARNING]
> 1. 多列分组前不重新排序会导致输出顺序与原表**错位**；
> 2. 同用户**同一秒有重复时间戳**时，按索引自动对齐会触发 `ValueError: cannot reindex on an axis with duplicate labels`。

```python
# ① 严格按 [*分组键, "ts"] 排序
df = df.sort_values(["user_id", "category", "ts"], kind="mergesort").reset_index(drop=True)
# ② groupby 加 sort=False 保持当前分组顺序
roll_cat = df.groupby(["user_id", "category"], sort=False).rolling("7D", on="ts", closed="left")["is_click"]
# ③ 顺序 100% 一一对应，直接 .to_numpy() 回填
df["uc_clk_7d"] = roll_cat.sum().fillna(0).to_numpy()
```

---

## 五、完整可运行实战代码

完整脚本（含同秒并发曝光用例与无数据穿越断言校验）见：
[`03_pandas_log_analytics/time_window_features.py`](../03_pandas_log_analytics/time_window_features.py)

---
上一篇：[Day 5：Pandas 交互表聚合（merge/groupby/agg/pivot_table）](day05_pandas_merge_groupby_pivot.md) | 下一篇：[Day 7：Pandas 收尾验收（缺失值填充、低频 ID 截断、内存压缩与 15 维宽表）](day07_pandas_missing_oov_memory_15d.md)
