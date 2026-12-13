"""Day 3 实战：数值稳定 Softmax（减去 max）与 LogSumExp 验证。"""

from __future__ import annotations

import numpy as np


def stable_softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """数值稳定的 Softmax（默认沿最后一个轴归一化）。"""
    x = np.asarray(x, dtype=np.float64)
    x_max = np.max(x, axis=axis, keepdims=True)
    exp_x = np.exp(x - x_max)
    return exp_x / np.sum(exp_x, axis=axis, keepdims=True)


def stable_log_softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """使用 LogSumExp 技巧计算数值稳定的 log(Softmax(x))。"""
    x = np.asarray(x, dtype=np.float64)
    x_max = np.max(x, axis=axis, keepdims=True)
    shifted = x - x_max
    log_sum_exp = np.log(np.sum(np.exp(shifted), axis=axis, keepdims=True))
    return shifted - log_sum_exp


def main() -> None:
    # 极端大数（易上溢）+ 极端负数（易下溢）
    logits = np.array(
        [
            [1000.0, 1001.0, 1002.0],
            [-1000.0, -999.0, -998.0],
        ]
    )

    probs = stable_softmax(logits, axis=1)
    log_probs = stable_log_softmax(logits, axis=1)

    assert np.allclose(probs.sum(axis=1), 1.0)
    assert np.allclose(probs[0], probs[1])
    assert np.allclose(np.exp(log_probs), probs)

    print("✅ 数值稳定 Softmax 输出：\n", np.round(probs, 4))
    print("✅ 数值稳定 Log-Softmax 输出：\n", np.round(log_probs, 4))


if __name__ == "__main__":
    main()
