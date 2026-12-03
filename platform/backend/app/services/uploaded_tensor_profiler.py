"""Profile caller-supplied Safetensors activation and weight tensors."""
from __future__ import annotations

import hashlib
import math
from typing import Any

import numpy as np
from safetensors.numpy import load

MAX_TENSOR_ELEMENTS = 2_000_000
MAX_TOTAL_ELEMENTS = 4_000_000
MAX_CHANNELS = 4096
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_SVD_RANK = 16
MAX_ABS_TENSOR_VALUE = 1e25


def _as_finite_matrix(arr: np.ndarray, name: str, *, activation: bool) -> tuple[np.ndarray, dict[str, Any]]:
    if arr.dtype.hasobject or not np.issubdtype(arr.dtype, np.number) or not np.isrealobj(arr):
        raise ValueError(f"tensor '{name}' must have a real numeric dtype")
    original_shape = tuple(int(d) for d in arr.shape)
    if arr.size == 0 or any(d < 1 for d in original_shape):
        raise ValueError(f"tensor '{name}' must not have an empty dimension")
    if activation:
        if arr.ndim < 2 or arr.shape[-1] < 2:
            raise ValueError(f"activation tensor '{name}' must have shape [..., channels] with at least 2 channels")
        matrix = arr.reshape(-1, arr.shape[-1])
    else:
        if arr.ndim != 2:
            raise ValueError(f"weight tensor '{name}' must be a rank-2 [input_channels, output_channels] matrix")
        matrix = arr
    if matrix.size > MAX_TENSOR_ELEMENTS or any(d > MAX_CHANNELS for d in matrix.shape):
        raise ValueError(f"tensor '{name}' exceeds the profiling limit ({MAX_TENSOR_ELEMENTS} elements or {MAX_CHANNELS} channels per axis)")
    matrix = np.asarray(matrix, dtype=np.float64)
    if not np.isfinite(matrix).all():
        raise ValueError(f"tensor '{name}' contains non-finite values")
    if np.max(np.abs(matrix)) > MAX_ABS_TENSOR_VALUE:
        raise ValueError(f"tensor '{name}' exceeds the supported absolute value limit {MAX_ABS_TENSOR_VALUE:g}")
    metadata = {"name": name, "shape": list(original_shape), "dtype": str(arr.dtype), "element_count": int(arr.size)}
    return matrix, metadata


def _channel_stats(matrix: np.ndarray) -> list[dict[str, Any]]:
    mean = np.mean(matrix, axis=0)
    centered = matrix - mean
    m2 = np.mean(centered * centered, axis=0)
    m4 = np.mean((centered * centered) ** 2, axis=0)
    max_abs = np.max(np.abs(matrix), axis=0)
    median_abs = np.median(np.abs(matrix), axis=0)
    result = []
    for i in range(matrix.shape[1]):
        variance = float(m2[i])
        kurtosis = float(m4[i] / (variance * variance)) if variance > 1e-24 else None
        median_value = float(median_abs[i])
        maximum = float(max_abs[i])
        ratio = maximum / median_value if median_value > 1e-15 else (0.0 if maximum <= 1e-15 else None)
        result.append({"channel": i, "kurtosis": round(kurtosis, 6) if kurtosis is not None else None,
                       "max_abs": round(maximum, 8), "median_abs": round(median_value, 8),
                       "outlier_ratio_x": round(ratio, 6) if ratio is not None else None,
                       "outlier_ratio_defined": ratio is not None})
    return result


def _randomized_svd_weight_scales(weights: np.ndarray, rank: int, seed: int, bits: int) -> tuple[list[float], dict[str, Any]]:
    k_dim, n_dim = weights.shape
    actual_rank = min(rank, k_dim, n_dim)
    qmax = (1 << (bits - 1)) - 1
    rng = np.random.default_rng(seed)
    omega = rng.standard_normal((n_dim, min(n_dim, actual_rank + 4)))
    basis, _ = np.linalg.qr(weights @ omega, mode="reduced")
    basis, _ = np.linalg.qr(weights @ (weights.T @ basis), mode="reduced")
    small = basis.T @ weights
    u_small, singular_values, vt = np.linalg.svd(small, full_matrices=False)
    u = basis @ u_small[:, :actual_rank]
    low_rank = (u * singular_values[:actual_rank]) @ vt[:actual_rank, :]
    residual = weights - low_rank
    scales = np.max(np.abs(residual), axis=1) / qmax
    total_energy = float(np.sum(weights * weights))
    residual_energy = float(np.sum(residual * residual))
    return [float(value) for value in scales], {
        "algorithm": "randomized_range_finder_one_power_iteration",
        "rank": actual_rank,
        "seed": seed,
        "residual_energy_fraction": round(residual_energy / total_energy, 8) if total_energy > 1e-24 else None,
        "quant_max": qmax,
    }


def profile_uploaded_safetensors(
    file_bytes: bytes,
    *,
    activation_tensor_name: str,
    weight_tensor_name: str,
    alpha: float = 0.5,
    target_bits: int = 4,
    svd_rank: int = 8,
) -> dict[str, Any]:
    if not file_bytes or len(file_bytes) > MAX_FILE_BYTES:
        raise ValueError(f"upload must be between 1 byte and {MAX_FILE_BYTES} bytes")
    if not math.isfinite(alpha) or not 0 <= alpha <= 1:
        raise ValueError("alpha must be between 0 and 1")
    if not 2 <= target_bits <= 8 or not 1 <= svd_rank <= MAX_SVD_RANK:
        raise ValueError(f"target_bits must be 2..8 and svd_rank must be 1..{MAX_SVD_RANK}")
    source_sha256 = hashlib.sha256(file_bytes).hexdigest()
    try:
        tensors = load(file_bytes)
    except Exception as exc:
        raise ValueError(f"invalid Safetensors file: {type(exc).__name__}") from exc
    if activation_tensor_name == weight_tensor_name:
        raise ValueError("activation and weight tensor keys must be different")
    missing = [name for name in (activation_tensor_name, weight_tensor_name) if name not in tensors]
    if missing:
        raise ValueError(f"tensor key not found: {', '.join(missing)}")
    activations, activation_meta = _as_finite_matrix(tensors[activation_tensor_name], activation_tensor_name, activation=True)
    weights, weight_meta = _as_finite_matrix(tensors[weight_tensor_name], weight_tensor_name, activation=False)
    k_dim = activations.shape[1]
    if weights.shape[0] != k_dim:
        raise ValueError(f"activation channel count {k_dim} does not match weight input dimension {weights.shape[0]}")
    if activations.size + weights.size > MAX_TOTAL_ELEMENTS:
        raise ValueError(f"selected tensors exceed the {MAX_TOTAL_ELEMENTS} element combined limit")
    seed = int(source_sha256[:8], 16)

    activation_channels = _channel_stats(activations)
    weight_channels = _channel_stats(weights.T)
    activation_max = np.max(np.abs(activations), axis=0)
    weight_max = np.max(np.abs(weights), axis=1)
    eps = 1e-12
    smoothquant_scales = np.maximum(activation_max, eps) ** alpha / np.maximum(weight_max, eps) ** (1.0 - alpha)
    awq_scales = np.maximum(np.mean(np.abs(activations), axis=0), eps) ** 0.5
    svd_scales, svd_meta = _randomized_svd_weight_scales(weights, svd_rank, seed, target_bits)

    channels = []
    for i in range(k_dim):
        channels.append({"channel": i,
                         "activation": activation_channels[i],
                         "weight": weight_channels[i],
                         "smoothquant_scale": round(float(smoothquant_scales[i]), 8),
                         "awq_salience_scale": round(float(awq_scales[i]), 8),
                         "svdquant_residual_scale": round(svd_scales[i], 8)})
    return {
        "telemetry_mode": "uploaded_safetensors_tensors", "claims_allowed": False,
        "source_sha256": source_sha256,
        "source_verification": "uploaded_bytes_hash_pinned_origin_unverified",
        "tensor_metadata": {"activations": activation_meta, "weights": weight_meta,
                            "activation_samples": int(activations.shape[0]),
                            "input_channels": int(k_dim), "output_channels": int(weights.shape[1])},
        "statistics_method": "central_moments_kurtosis_and_max_over_median_abs_with_axis_zero_channels",
        "calibration_candidates": {
            "smoothquant": {"formula": "max_abs_activation^alpha / max_abs_weight^(1-alpha)", "alpha": alpha},
            "awq": {"formula": "mean_abs_activation^0.5", "salience_exponent": 0.5},
            "svdquant": {**svd_meta, "scale_formula": "per_input_channel_residual_max_abs / signed_quant_max"},
        },
        "channel_count": k_dim,
        "channels": channels,
    }
