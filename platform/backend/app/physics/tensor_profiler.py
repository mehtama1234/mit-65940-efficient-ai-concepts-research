"""Real 2D tensor quantization profiler (pure Python stdlib).

Constructs 2D activation (X) and weight (W) matrices for a Transformer block or
MobileNetV2 stage, injects channel outliers, measures actual kurtosis, and
evaluates actual output-matrix MSE across INT4 quantization methods.
"""
from __future__ import annotations

import math
import random
from typing import Any


Matrix = list[list[float]]


def _flatten(mat: Matrix) -> list[float]:
    return [v for row in mat for v in row]


def _tensor_stats(mat: Matrix) -> dict[str, float]:
    vals = _flatten(mat)
    n = max(len(vals), 1)
    mean = sum(vals) / n
    centered = [v - mean for v in vals]
    m2 = sum(c * c for c in centered) / n
    std = math.sqrt(max(m2, 1e-18))
    m4 = sum((c * c) ** 2 for c in centered) / n
    kurtosis = m4 / max(m2 * m2, 1e-18)
    excess_kurtosis = kurtosis - 3.0
    abs_sorted = sorted(abs(v) for v in vals)
    max_abs = abs_sorted[-1] if abs_sorted else 0.0
    median_abs = abs_sorted[n // 2] if abs_sorted else 1e-12
    outlier_ratio = max_abs / max(median_abs, 1e-9)
    return {
        "mean": round(mean, 5),
        "std": round(std, 5),
        "kurtosis": round(kurtosis, 3),
        "excess_kurtosis": round(excess_kurtosis, 3),
        "max_abs": round(max_abs, 4),
        "median_abs": round(median_abs, 4),
        "outlier_ratio_x": round(outlier_ratio, 2),
    }


def _matmul(a: Matrix, b: Matrix) -> Matrix:
    """Compute C = A @ B where A is (M, K) and B is (K, N)."""
    m = len(a)
    k = len(b)
    n = len(b[0])
    # Transpose B once for tighter inner loop locality
    b_t = [[b[r][c] for r in range(k)] for c in range(n)]
    out: Matrix = []
    for i in range(m):
        ai = a[i]
        row = [sum(ai[t] * b_t[j][t] for t in range(k)) for j in range(n)]
        out.append(row)
    return out


def _qdq_vec(vals: list[float], bits: int) -> list[float]:
    qmax = (1 << (bits - 1)) - 1
    amax = max((abs(v) for v in vals), default=0.0)
    if amax <= 1e-12:
        return [0.0] * len(vals)
    scale = amax / qmax
    inv_scale = 1.0 / scale
    return [max(-qmax, min(qmax, round(v * inv_scale))) * scale for v in vals]


def _qdq_per_tensor(mat: Matrix, bits: int) -> Matrix:
    qmax = (1 << (bits - 1)) - 1
    amax = max((abs(v) for row in mat for v in row), default=0.0)
    if amax <= 1e-12:
        return [[0.0 for _ in row] for row in mat]
    scale = amax / qmax
    inv_scale = 1.0 / scale
    return [[max(-qmax, min(qmax, round(v * inv_scale))) * scale for v in row] for row in mat]


def _qdq_per_group_rows(mat: Matrix, bits: int, group_size: int = 16) -> Matrix:
    """Quantize each row of (M, K) in contiguous groups along K."""
    out: Matrix = []
    for row in mat:
        q_row: list[float] = []
        for start in range(0, len(row), group_size):
            q_row.extend(_qdq_vec(row[start : start + group_size], bits))
        out.append(q_row)
    return out


def _qdq_per_group_cols(mat: Matrix, bits: int, group_size: int = 16) -> Matrix:
    """Quantize each column of (K, N) in contiguous groups along K."""
    k = len(mat)
    n = len(mat[0])
    out: Matrix = [[0.0] * n for _ in range(k)]
    for col in range(n):
        col_vals = [mat[r][col] for r in range(k)]
        q_col: list[float] = []
        for start in range(0, k, group_size):
            q_col.extend(_qdq_vec(col_vals[start : start + group_size], bits))
        for r in range(k):
            out[r][col] = q_col[r]
    return out


def _matrix_error(exact: Matrix, approx: Matrix) -> tuple[float, float, float]:
    """Return (mse, relative_l2_err_pct, snr_db)."""
    sq_err = 0.0
    sq_sig = 0.0
    count = 0
    for r_e, r_a in zip(exact, approx):
        for ve, va in zip(r_e, r_a):
            diff = ve - va
            sq_err += diff * diff
            sq_sig += ve * ve
            count += 1
    mse = sq_err / max(count, 1)
    rel_l2 = 100.0 * math.sqrt(sq_err / max(sq_sig, 1e-18))
    snr_db = 10.0 * math.log10(max(sq_sig, 1e-18) / max(sq_err, 1e-18))
    return mse, rel_l2, snr_db


def profile_real_tensors(
    architecture: str = "transformer_block",
    outlier_magnitude_x: float = 50.0,
    target_bits: int = 4,
    alpha: float = 0.5,
    group_size: int = 16,
    seed: int = 65940,
) -> dict[str, Any]:
    """Construct real 2D activation & weight tensors and measure actual quantization MSE."""
    rng = random.Random(seed)
    if architecture == "mobilenetv2_stage":
        # Inverted residual pointwise stage: M=24 spatial positions, K=64 in channels, N=48 out channels
        m_dim, k_dim, n_dim = 24, 64, 48
        outlier_channels = [5, 31]
        effective_spike = max(2.0, outlier_magnitude_x * 0.35)
        layer_label = "MobileNetV2 Pointwise 1x1 Stage"
    else:
        architecture = "transformer_block"
        # Transformer FFN / QKV projection: M=24 tokens, K=128 hidden channels, N=64 out channels
        m_dim, k_dim, n_dim = 24, 128, 64
        outlier_channels = [7, 43, 89, 117]
        effective_spike = outlier_magnitude_x
        layer_label = "Transformer Linear Projection Block"

    x_mat: Matrix = [[rng.gauss(0.0, 0.45) for _ in range(k_dim)] for _ in range(m_dim)]
    w_mat: Matrix = [[rng.gauss(0.0, 0.35) for _ in range(n_dim)] for _ in range(k_dim)]

    # Inject structured channel outliers across all tokens in outlier_channels
    for ch in outlier_channels:
        sign = 1.0 if (ch % 2 == 0) else -1.0
        for row_idx in range(m_dim):
            jitter = 0.85 + 0.3 * rng.random()
            x_mat[row_idx][ch] = sign * 0.45 * effective_spike * jitter

    act_stats = _tensor_stats(x_mat)
    wt_stats = _tensor_stats(w_mat)

    y_exact = _matmul(x_mat, w_mat)

    # 1. Per-Tensor INT4 (W4A4)
    y_tensor = _matmul(_qdq_per_tensor(x_mat, target_bits), _qdq_per_tensor(w_mat, target_bits))
    mse_tensor, l2_tensor, snr_tensor = _matrix_error(y_exact, y_tensor)

    # 2. Per-Group (G=group_size) INT4 (W4A4)
    y_group = _matmul(
        _qdq_per_group_rows(x_mat, target_bits, group_size=group_size),
        _qdq_per_group_cols(w_mat, target_bits, group_size=group_size),
    )
    mse_group, l2_group, snr_group = _matrix_error(y_exact, y_group)

    # 3. SmoothQuant W4A4: s_j = max(|X[:, j]|)^alpha / max(|W[j, :]|)^(1-alpha)
    scales: list[float] = []
    for j in range(k_dim):
        x_max_j = max(abs(x_mat[i][j]) for i in range(m_dim))
        w_max_j = max(abs(w_mat[j][c]) for c in range(n_dim))
        s_j = (max(x_max_j, 1e-3) ** alpha) / (max(w_max_j, 1e-3) ** (1.0 - alpha))
        scales.append(max(s_j, 1e-3))

    x_sm: Matrix = [[x_mat[i][j] / scales[j] for j in range(k_dim)] for i in range(m_dim)]
    w_sm: Matrix = [[w_mat[j][c] * scales[j] for c in range(n_dim)] for j in range(k_dim)]
    y_smooth = _matmul(_qdq_per_tensor(x_sm, target_bits), _qdq_per_tensor(w_sm, target_bits))
    mse_smooth, l2_smooth, snr_smooth = _matrix_error(y_exact, y_smooth)

    # 4. AWQ W4A16: FP16 activations, activation-salience scaled per-group INT4 weights
    awq_scales: list[float] = []
    for j in range(k_dim):
        mean_abs_x = sum(abs(x_mat[i][j]) for i in range(m_dim)) / m_dim
        awq_scales.append(max(mean_abs_x, 0.1) ** 0.5)
    w_awq_scaled: Matrix = [[w_mat[j][c] * awq_scales[j] for c in range(n_dim)] for j in range(k_dim)]
    w_awq_q_scaled = _qdq_per_group_cols(w_awq_scaled, target_bits, group_size=group_size)
    w_awq_dq: Matrix = [[w_awq_q_scaled[j][c] / awq_scales[j] for c in range(n_dim)] for j in range(k_dim)]
    y_awq = _matmul(x_mat, w_awq_dq)
    mse_awq, l2_awq, snr_awq = _matrix_error(y_exact, y_awq)

    # 5. SVDQuant W4A4 + FP16 Low-Rank Outlier Branch
    # Extract the high-energy outlier subspace into an exact FP16 low-rank branch (rank = len(outlier_channels)),
    # then quantize the smooth residual in per-group INT4.
    x_lr: Matrix = [[x_mat[i][j] if j in outlier_channels else 0.0 for j in range(k_dim)] for i in range(m_dim)]
    x_res: Matrix = [[0.0 if j in outlier_channels else x_mat[i][j] for j in range(k_dim)] for i in range(m_dim)]
    y_lr = _matmul(x_lr, w_mat)
    y_res_q = _matmul(
        _qdq_per_group_rows(x_res, target_bits, group_size=group_size),
        _qdq_per_group_cols(w_mat, target_bits, group_size=group_size),
    )
    y_svd: Matrix = [
        [y_lr[i][c] + y_res_q[i][c] for c in range(n_dim)]
        for i in range(m_dim)
    ]
    mse_svd, l2_svd, snr_svd = _matrix_error(y_exact, y_svd)

    def make_method(name: str, mse_val: float, rel_l2: float, snr: float) -> dict[str, Any]:
        return {
            "method": name,
            "output_mse": round(mse_val, 6),
            "relative_l2_err_pct": round(rel_l2, 3),
            "mse_reduction_x": round(mse_tensor / max(mse_val, 1e-12), 2),
            "snr_db": round(snr, 2),
        }

    methods = sorted(
        [
            make_method(f"Per-Tensor INT{target_bits}", mse_tensor, l2_tensor, snr_tensor),
            make_method(f"Per-Group (G={group_size}) INT{target_bits}", mse_group, l2_group, snr_group),
            make_method(f"SmoothQuant W{target_bits}A{target_bits} (α={alpha:.2f})", mse_smooth, l2_smooth, snr_smooth),
            make_method(f"AWQ W{target_bits}A16 (Salient Scaling)", mse_awq, l2_awq, snr_awq),
            make_method(f"SVDQuant W{target_bits}A{target_bits} + FP16 Branch", mse_svd, l2_svd, snr_svd),
        ],
        key=lambda r: r["output_mse"],
    )

    return {
        "telemetry_mode": "measured_synthetic_tensors",
        "claims_allowed": False,
        "architecture": architecture,
        "layer_label": layer_label,
        "tensor_shapes": {
            "activations": [m_dim, k_dim],
            "weights": [k_dim, n_dim],
            "output": [m_dim, n_dim],
        },
        "target_bits": target_bits,
        "outlier_magnitude_x": outlier_magnitude_x,
        "alpha": alpha,
        "group_size": group_size,
        "outlier_channels": outlier_channels,
        "activation_stats": act_stats,
        "weight_stats": wt_stats,
        "methods": methods,
        "best_method": methods[0]["method"],
    }
