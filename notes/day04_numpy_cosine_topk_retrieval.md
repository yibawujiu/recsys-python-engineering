# Day 4：NumPy 向量化矩阵运算与双塔相似度检索实战

> [!NOTE]
> **今日学习目标 & 收尾验收**
> 1. 理解**双塔召回（Two-Tower Retrieval）**的向量底座，学会把双层 `for` 循环翻译成**纯矩阵乘法**。
> 2. 掌握**无 `for` 循环批量计算 Cosine Similarity（余弦相似度矩阵）**及零向量防 `NaN` 处理。
> 3. 掌握 **`np.argpartition` + `np.take_along_axis`** 实现线性时间复杂度的批量 Top-K 检索。
> 4. **收尾验收**：实现 `1000` 个用户向量 × `10000` 个物品向量的纯 NumPy Top-20 检索，并理解海量场景下的**分批防 OOM** 优化。

---

## 一、双塔召回到底在算什么？

在搜索/广告/推荐系统中，**双塔模型**会把用户和物品分别编码成同维度的 Embedding 向量（例如 `D = 128` 维）：
- **用户矩阵 `U`**：`shape = (1000, 128)`
- **物品矩阵 `V`**：`shape = (10000, 128)`

**任务目标**：为每个用户从 10000 个物品中找出余弦相似度最高的 **Top-20**：
- 输出 `top_idx`：`shape = (1000, 20)`
- 输出 `top_scores`：`shape = (1000, 20)`

---

## 二、第一关：把余弦相似度翻译成纯矩阵运算

两个向量 $u, v$ 的余弦相似度公式：
$$\cos(u, v) = \frac{u \cdot v}{\|u\|_2 \cdot \|v\|_2} = \left(\frac{u}{\|u\|_2}\right) \cdot \left(\frac{v}{\|v\|_2}\right)$$

**核心洞察**：只要先把每个向量按行做 L2 归一化（变成单位向量），**余弦相似度就退化成了纯内积**！

```python
# 1. 按行 L2 归一化，np.maximum 防止全零冷启动用户除以 0 产生 NaN
u_unit = U / np.maximum(np.linalg.norm(U, axis=1, keepdims=True), 1e-12)
v_unit = V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)

# 2. 一行矩阵乘法算出 1000 万对相似度：(1000, 128) @ (128, 10000) -> (1000, 10000)
sim_matrix = u_unit @ v_unit.T
```

> [!TIP]
> 线上双塔召回服务中，**物品矩阵 `v_unit` 都是离线提前归一化好的**；线上只需对实时请求的用户向量做一次归一化，再做内积检索（或送入 Faiss / ScaNN）即可。

---

## 三、第二关：无 `for` 循环批量取 Top-20（`argpartition` 加速）

| 写法 | 底层算法 | 时间复杂度 | 说明 |
| :--- | :--- | :--- | :--- |
| `np.argsort(-sim, axis=1)[:, :20]` | 全排序 | $O(M \cdot N \log N)$ | 后 9980 名白白排了序 |
| **`np.argpartition` + 局部精排** | **Quickselect 快速选择** | **$O(M \cdot (N + K \log K))$** | 线性挑出前 20 名，只对这 20 列精排！ |

```python
k = 20
# ① 线性粗筛：加负号找最大的 k 个，kth=k-1 防止 k==N 时越界
part_idx = np.argpartition(-sim_matrix, kth=k - 1, axis=1)[:, :k]  # (1000, 20)
# ② 按花名册每行精准提取对应分数
part_scores = np.take_along_axis(sim_matrix, part_idx, axis=1)     # (1000, 20)
# ③ 仅对这 20 列做降序精排
order = np.argsort(-part_scores, axis=1)                           # (1000, 20)
# ④ 按名次重排物品编号与分数
top_idx = np.take_along_axis(part_idx, order, axis=1)              # (1000, 20)
top_scores = np.take_along_axis(part_scores, order, axis=1)        # (1000, 20)
```

---

## 四、收尾验收与分批防 OOM 进阶

完整可运行代码（含 `argsort` vs `argpartition` 速度对比、三方结果一致性校验及**超大规模分批防 OOM 检索**）见：
[`02_numpy_vector_retrieval/cosine_topk_retrieval.py`](../02_numpy_vector_retrieval/cosine_topk_retrieval.py)

---

## 五、官方参考文档

- `np.argpartition`：https://numpy.org/doc/stable/reference/generated/numpy.argpartition.html
- `np.take_along_axis`：https://numpy.org/doc/stable/reference/generated/numpy.take_along_axis.html

---
上一篇：[Day 3：NumPy 核心——内存布局、切片视图、广播机制与轴向聚合](day03_numpy_memory_broadcasting_axis.md) | 下一篇：[Day 5：Pandas 交互表聚合（merge/groupby/agg/pivot_table）](day05_pandas_merge_groupby_pivot.md)
