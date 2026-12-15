"""
Probability Calibration & Confidence Threshold Selection
========================================================
Implements:
1. Temperature Scaling (Guo et al., 2017) fitted on validation logits via NLL minimization.
2. Expected Calibration Error (ECE) & Brier Score computation.
3. Selective accuracy vs. coverage threshold analysis on validation data.
4. Reliability diagram generation.
"""

from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import minimize_scalar


def softmax_np(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    """Numerically stable softmax with scalar temperature scaling."""
    scaled = np.asarray(logits, dtype=np.float64) / max(float(temperature), 1e-4)
    shifted = scaled - np.max(scaled, axis=1, keepdims=True)
    exp_vals = np.exp(shifted)
    return exp_vals / np.sum(exp_vals, axis=1, keepdims=True)


def compute_nll(logits: np.ndarray, targets: np.ndarray, temperature: float = 1.0) -> float:
    """Compute mean Negative Log-Likelihood (cross-entropy) for logits at temperature T."""
    probs = softmax_np(logits, temperature=temperature)
    idx = np.arange(len(targets))
    p_true = np.clip(probs[idx, targets], 1e-12, 1.0)
    return float(-np.mean(np.log(p_true)))


def fit_temperature(val_logits: np.ndarray, val_targets: np.ndarray) -> float:
    """Fit optimal scalar temperature T > 0 on validation logits by minimizing NLL."""
    if len(val_logits) == 0:
        return 1.0

    logits_f64 = np.asarray(val_logits, dtype=np.float64)
    targets_i64 = np.asarray(val_targets, dtype=np.int64)
    res = minimize_scalar(
        lambda t: compute_nll(logits_f64, targets_i64, float(t)),
        bounds=(0.25, 5.0),
        method="bounded",
    )
    return round(float(res.x), 4) if res.success else 1.0


def compute_ece_and_brier(
    probs: np.ndarray,
    targets: np.ndarray,
    n_bins: int = 10,
) -> Dict[str, Any]:
    """Compute Expected Calibration Error (ECE), Brier score, and reliability bin stats."""
    if len(probs) == 0:
        return {"ece": 0.0, "brier": 0.0, "bins": []}

    confidences = np.max(probs, axis=1)
    preds = np.argmax(probs, axis=1)
    accuracies = (preds == targets).astype(np.float64)

    # Multi-class Brier score
    one_hot = np.zeros_like(probs)
    one_hot[np.arange(len(targets)), targets] = 1.0
    brier = float(np.mean(np.sum((probs - one_hot) ** 2, axis=1)))

    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bins_info: List[Dict[str, Any]] = []
    n = len(targets)

    for i in range(n_bins):
        lo, hi = bin_edges[i], bin_edges[i + 1]
        if i == 0:
            mask = (confidences >= lo) & (confidences <= hi)
        else:
            mask = (confidences > lo) & (confidences <= hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            bin_acc = float(np.mean(accuracies[mask]))
            bin_conf = float(np.mean(confidences[mask]))
            ece += (cnt / n) * abs(bin_acc - bin_conf)
            bins_info.append({
                "bin_low": round(float(lo), 2),
                "bin_high": round(float(hi), 2),
                "count": cnt,
                "accuracy": round(bin_acc, 4),
                "confidence": round(bin_conf, 4),
            })

    return {
        "ece": round(float(ece), 4),
        "brier": round(float(brier), 4),
        "mean_conf_correct": round(float(np.mean(confidences[accuracies == 1])), 4) if np.any(accuracies == 1) else 0.0,
        "mean_conf_incorrect": round(float(np.mean(confidences[accuracies == 0])), 4) if np.any(accuracies == 0) else 0.0,
        "bins": bins_info,
    }


def evaluate_threshold_sweep(
    probs: np.ndarray,
    targets: np.ndarray,
    thresholds: List[float] = None,
) -> Tuple[List[Dict[str, Any]], float]:
    """
    Sweep confidence thresholds on validation probabilities to study selective accuracy vs coverage.
    Selects a threshold balancing selective accuracy (>= 85% target or highest F-coverage tradeoff)
    without discarding too much valid coverage.
    """
    if thresholds is None:
        thresholds = [0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80]

    confidences = np.max(probs, axis=1)
    preds = np.argmax(probs, axis=1)
    correct = (preds == targets)
    total = len(targets)

    rows: List[Dict[str, Any]] = []
    best_thresh = 0.50
    qualifying = []

    for th in thresholds:
        accepted = confidences >= th
        n_acc = int(np.sum(accepted))
        coverage = n_acc / max(1, total)
        sel_acc = float(np.mean(correct[accepted])) if n_acc > 0 else 0.0
        rows.append({
            "threshold": th,
            "accepted_count": n_acc,
            "coverage": round(coverage, 4),
            "selective_accuracy": round(sel_acc, 4),
        })
        if sel_acc >= 0.85 and coverage >= 0.50:
            qualifying.append((th, sel_acc, coverage))

    if qualifying:
        # Choose the highest-coverage (lowest threshold) operating point achieving >= 85% val selective accuracy
        best_thresh = qualifying[0][0]
    else:
        # Fallback: maximize F-score of selective accuracy & coverage with minimum floor 0.45
        candidates = [r for r in rows if r["threshold"] >= 0.45 and r["coverage"] > 0]
        if candidates:
            best_row = max(
                candidates,
                key=lambda r: (2 * r["selective_accuracy"] * r["coverage"])
                / max(1e-6, r["selective_accuracy"] + r["coverage"]),
            )
            best_thresh = best_row["threshold"]

    return rows, best_thresh


def save_reliability_diagram(
    uncal_stats: Dict[str, Any],
    cal_stats: Dict[str, Any],
    temperature: float,
    output_path: str,
) -> None:
    """Save side-by-side reliability diagram comparing raw vs temperature-scaled confidence."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    for ax, stats, title in [
        (axes[0], uncal_stats, f"Before Calibration (T=1.00, ECE={uncal_stats['ece']:.3f})"),
        (axes[1], cal_stats, f"After Temperature Scaling (T={temperature:.2f}, ECE={cal_stats['ece']:.3f})"),
    ]:
        ax.plot([0, 1], [0, 1], "--", color="#64748B", label="Perfect Calibration")
        bins = stats.get("bins", [])
        if bins:
            confs = [b["confidence"] for b in bins]
            accs = [b["accuracy"] for b in bins]
            ax.bar(confs, accs, width=0.08, alpha=0.82, color="#2D6A4F", edgecolor="#133E2B", label="Empirical Accuracy")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_xlabel("Predicted Confidence")
        ax.set_title(title, fontsize=10)
        ax.grid(alpha=0.25)
        ax.legend(loc="upper left", fontsize=8)
    axes[0].set_ylabel("Empirical Accuracy")
    plt.tight_layout()
    plt.savefig(output_path, dpi=220)
    plt.close()
