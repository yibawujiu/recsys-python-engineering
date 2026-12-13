"""Day 4 实战：无 for 循环批量余弦相似度矩阵 + 1000×10000 纯 NumPy Top-20 检索。"""

from __future__ import annotations

import time
import numpy as np


def l2_normalize(x: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    """按行 L2 归一化：(N, D) -> (N, D)，防止全零向量导致除以 0 产生 NaN。"""
    norms = np.linalg.norm(x, axis=1, keepdims=True)
    return x / np.maximum(norms, eps)


def batch_cosine_sim(users: np.ndarray, items: np.ndarray) -> np.ndarray:
    """无 for 循环批量计算余弦相似度：(M, D) x (N, D) -> (M, N)。"""
    return l2_normalize(users) @ l2_normalize(items).T


def topk_retrieval(sim: np.ndarray, k: int = 20) -> tuple[np.ndarray, np.ndarray]:
    """线性粗筛 (argpartition) + 局部精排 (argsort)，复杂度 O(M * (N + K log K))。"""
    k = min(k, sim.shape[1])
    part_idx = np.argpartition(-sim, kth=k - 1, axis=1)[:, :k]
    part_scores = np.take_along_axis(sim, part_idx, axis=1)

    order = np.argsort(-part_scores, axis=1)
    top_idx = np.take_along_axis(part_idx, order, axis=1)
    top_scores = np.take_along_axis(part_scores, order, axis=1)
    return top_idx, top_scores


def batched_topk_retrieval(
    users: np.ndarray,
    items: np.ndarray,
    k: int = 20,
    batch_size: int = 256,
) -> tuple[np.ndarray, np.ndarray]:
    """超大规模场景下的分批检索，避免完整 (M, N) 相似度矩阵撑爆内存。"""
    u_unit = l2_normalize(users)
    v_unit_t = l2_normalize(items).T

    all_idx: list[np.ndarray] = []
    all_scores: list[np.ndarray] = []
    for start in range(0, len(u_unit), batch_size):
        sim_batch = u_unit[start : start + batch_size] @ v_unit_t
        idx_b, score_b = topk_retrieval(sim_batch, k=k)
        all_idx.append(idx_b)
        all_scores.append(score_b)

    return np.vstack(all_idx), np.vstack(all_scores)


def main() -> None:
    rng = np.random.default_rng(42)
    m, n, d, k = 1_000, 10_000, 128, 20

    users = rng.standard_normal((m, d), dtype=np.float32)
    items = rng.standard_normal((n, d), dtype=np.float32)
    users[0] = 0.0  # 全零冷启动用户，验证数值稳定性

    t0 = time.perf_counter()
    sim = batch_cosine_sim(users, items)
    t_sim = (time.perf_counter() - t0) * 1000

    t1 = time.perf_counter()
    naive_idx = np.argsort(-sim, axis=1)[:, :k]
    naive_scores = np.take_along_axis(sim, naive_idx, axis=1)
    t_naive = (time.perf_counter() - t1) * 1000

    t2 = time.perf_counter()
    top_idx, top_scores = topk_retrieval(sim, k=k)
    t_fast = (time.perf_counter() - t2) * 1000

    batch_idx, batch_scores = batched_topk_retrieval(users, items, k=k, batch_size=256)

    assert sim.shape == (m, n)
    assert not np.isnan(sim).any(), "出现了 NaN！"
    assert np.allclose(naive_scores, top_scores), "argpartition 与全排序结果不一致！"
    assert np.allclose(top_scores, batch_scores), "分批检索结果与全量检索不一致！"
    assert np.array_equal(top_idx[1:], batch_idx[1:])

    print(f"✅ 相似度矩阵 {sim.shape} ({sim.nbytes / 1024 / 1024:.1f} MB) | 耗时: {t_sim:.1f} ms")
    print(f"⏱️ argsort 全排序耗时:      {t_naive:.1f} ms")
    print(f"🚀 argpartition 局部排耗时: {t_fast:.1f} ms（提速 {t_naive / t_fast:.1f}x）")
    print("✅ 全排序 / argpartition / 分批检索三方一致性校验通过！")
    print("\n用户 #1 召回 Top-5：")
    for rank in range(5):
        print(f"  Rank {rank + 1}: item_{top_idx[1, rank]:05d} | cosine = {top_scores[1, rank]:.4f}")


if __name__ == "__main__":
    main()
