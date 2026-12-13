# Day 3：NumPy 核心——内存布局、切片视图、广播机制与轴向聚合

> [!NOTE]
> **今日学习目标**
> 1. 理解 `ndarray` 的**连续内存布局**与 `strides`（步长），明白为什么 NumPy 比 Python `list` 快几十倍。
> 2. 分清**视图（View）与拷贝（Copy）**，写出零拷贝高性能代码，同时避开“误改原数组”的经典坑。
> 3. 牢记 **Broadcasting 广播机制**的两条判断规则，用 `[:, None]` 轻松对齐任意形状。
> 4. 用“**压扁维度**”口诀彻底掌握 `axis` 轴向聚合与 `keepdims=True` 的黄金配合，并手撕**数值稳定 Softmax**。

---

## 一、`ndarray` 内存布局：为什么它这么快？

### 1. 散装快递 vs 连续集装箱

| 对比维度 | Python 原生 `list` | NumPy `ndarray` |
| :--- | :--- | :--- |
| **生活比喻** | 一排写着“取件码”的纸条（指针），真东西散落各处 | 一排**紧挨着、大小完全相同**的连续储物格 |
| **数据类型** | 什么都能塞，每次计算都要逐个查类型 | 必须统一 `dtype`（如全为 `int64` / `float32`） |
| **计算速度** | 慢（逐个拆箱、解释器循环开销大） | 极快（底层 C 循环 + CPU 缓存命中 + SIMD 向量化） |

### 2. 看懂 `ndarray` 的 4 张身份证

不管数组是二维还是高维，它在电脑内存里**本质上都是一条铺平的直线**。NumPy 靠 4 个元信息把它还原成多维形状：
1. **`data`**：连续内存的起点地址；
2. **`dtype`**：每个元素占几字节（如 `int64` = 8 字节，`float32` = 4 字节）；
3. **`shape`**：每个维度的长度；
4. **`strides`（步长）**：在每个维度前进 1 步，需要在内存里跳过多少**字节**。

```python
import numpy as np

a = np.array([[1, 2, 3],
              [4, 5, 6]], dtype=np.int64)  # 每个数占 8 字节

print("shape:", a.shape)      # (2, 3)
print("strides:", a.strides)  # (24, 8) -> 下一行跳 24 字节，下一列跳 8 字节
```

> [!TIP]
> NumPy 默认使用 **C-order（行优先）**，同一行的数据在内存里紧挨着，因此按行访问的 CPU 缓存命中率更高、速度更快。

---

## 二、切片视图（View）vs 拷贝（Copy）

普通切片、转置 `.T`、多数 `reshape` **不会复制数据**，只是改了 `起点`、`shape`、`strides` 返回一个**视图（View）**。

| 操作方式 | 返回类型 | 是否共享内存 | 常见写法示例 |
| :--- | :--- | :--- | :--- |
| **普通切片** | **View（视图）** | ✅ 共享 | `a[1:3]`, `a[:, ::2]` |
| **转置 / 多数 `reshape`** | **View（视图）** | ✅ 共享 | `a.T`, `a.reshape(3, 2)` |
| **花式索引（传列表/整数数组）** | **Copy（拷贝）** | ❌ 独立内存 | `a[[0, 2]]` |
| **布尔掩码过滤** | **Copy（拷贝）** | ❌ 独立内存 | `a[a > 20]` |
| **显式复制** | **Copy（拷贝）** | ❌ 独立内存 | `a[1:3].copy()` |

> [!WARNING]
> 只要你打算**修改切片出来的子数组**，又不想污染原数组，请务必显式加上 `.copy()`！可用 `np.shares_memory(a, b)` 检验是否共享内存。

---

## 三、Broadcasting 广播机制

把两个数组的 `shape` **靠右对齐**，从右往左逐位比较：
1. **位数不够的，在左边补 `1`**；
2. **每一对维度必须「相等」或「其中一个是 `1`」**，否则报错 `ValueError`。

| 数组 A 形状 | 数组 B 形状 | 左边补 1 对齐后 | 能否广播 | 结果形状 | 说明 |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `(1000, 3)` | `(3,)` | `(1000, 3)` vs `(1, 3)` | ✅ | `(1000, 3)` | 给每列加偏置 |
| `(3, 1)` | `(1, 4)` | `(3, 1)` vs `(1, 4)` | ✅ | `(3, 4)` | 算两两组合/外积/距离矩阵 |
| `(2, 3)` | `(2,)` | `(2, 3)` vs `(1, 2)` | ❌ | 报错 | 最右列 `3 ≠ 2` 且都不是 `1` |
| `(2, 3)` | `(2, 1)` | `(2, 3)` vs `(2, 1)` | ✅ | `(2, 3)` | 用 `[:, None]` 升维救场！ |

---

## 四、轴向聚合 (`axis`) 与 `keepdims=True`

> [!TIP]
> **终极口诀**：**`axis=k`，就是把 `shape` 里的第 `k` 个维度“压扁吃掉”！**
> 加上 **`keepdims=True`**，被压扁的维度会保留为 `1`，刚好能和原数组无缝触发广播！

```python
X = np.array([[1., 2., 3.],
              [4., 5., 6.]])              # shape = (2, 3)

row_sum = X.sum(axis=1, keepdims=True)    # shape = (2, 1)
probs = X / row_sum                       # (2, 3) / (2, 1) 无缝广播！
```

---

## 五、学完自检题：手撕数值稳定 Softmax（减去 max）

标准 Softmax 公式：
$$\text{Softmax}(x_i) = \frac{e^{x_i}}{\sum_j e^{x_j}}$$

- **直接算会炸**：极大正数（`float64 > 709`）导致 `exp` **上溢成 `inf`**（`inf / inf = nan`）；极大负数（如 `-1000`）导致**下溢成 `0.0`**（`0.0 / 0.0 = nan`）。
- **减去最大值 $M = \max(x)$ 恒等变形**：
$$\frac{e^{x_i}}{\sum_j e^{x_j}} = \frac{e^{x_i - M}}{\sum_j e^{x_j - M}}$$
  - 此时 $x_i - M \le 0 \implies e^{x_i - M} \in (0, 1]$，彻底消灭上溢；
  - 至少有一项 $e^0 = 1$，分母 $\ge 1$，彻底消灭除以 `0`。

完整可运行代码（含 LogSumExp 技巧）见：[`02_numpy_vector_retrieval/stable_softmax.py`](../02_numpy_vector_retrieval/stable_softmax.py)

---

## 六、延伸资料

- NumPy 广播机制详解：https://numpy.org/doc/stable/user/basics.broadcasting.html
- NumPy 视图与拷贝：https://numpy.org/doc/stable/user/basics.copies.html
- NumPy 内部内存布局（`strides`）：https://numpy.org/doc/stable/dev/internals.html

---
上一篇：[Day 2：collections、functools、类型注解与百万行 CSV 流式统计](day02_collections_functools_typing.md) | 下一篇：[Day 4：NumPy 向量化矩阵运算与双塔余弦相似度 Top-K 检索实战](day04_numpy_cosine_topk_retrieval.md)
