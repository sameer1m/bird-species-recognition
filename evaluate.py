"""
Standalone Model Evaluation & Calibration Audit Utility
=====================================================
Evaluates a saved PyTorch checkpoint on a held-out test ImageFolder directory,
producing Top-1, Top-3, Top-5 accuracy, Macro/Weighted Precision/Recall/F1,
ECE/Brier calibration metrics, per-class report, and confusion matrix.
"""

import argparse
import json
import os

import numpy as np

try:
    import torch
    import torch.nn as nn
    from torch.utils.data import DataLoader
    from torchvision.datasets import ImageFolder
    from sklearn.metrics import classification_report, precision_recall_fscore_support
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

from calibration import compute_ece_and_brier, softmax_np
from model import MODEL_INPUT_SIZES, build_model, get_inference_transforms
from train import save_confusion_matrix_plot


def evaluate_checkpoint(
    checkpoint_path: str,
    test_dir: str,
    output_dir: str = "./evaluation_results",
    batch_size: int = 16,
):
    if not TORCH_AVAILABLE:
        print("[ERROR] PyTorch or Scikit-learn not installed.")
        return

    if not os.path.exists(checkpoint_path):
        print(f"[ERROR] Checkpoint file not found: {checkpoint_path}")
        return

    if not os.path.exists(test_dir):
        print(f"[ERROR] Test directory not found: {test_dir}")
        return

    os.makedirs(output_dir, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=False)

    classes = checkpoint.get("classes", [])
    model_type = checkpoint.get("model_type", "efficientnet_b0").lower().replace("-", "_")
    img_size = int(checkpoint.get("img_size", MODEL_INPUT_SIZES.get(model_type, 224)))
    temperature = float(checkpoint.get("temperature", 1.0))

    transform = get_inference_transforms(img_size=img_size)
    test_dataset = ImageFolder(test_dir, transform=transform)
    if not classes:
        classes = test_dataset.classes
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False, num_workers=0)

    model = build_model(model_name=model_type, num_classes=len(classes), pretrained=False)
    state = checkpoint.get("state_dict") or checkpoint.get("model_state_dict") or checkpoint
    model.load_state_dict(state)
    model.to(device)
    model.eval()

    all_logits = []
    all_targets = []
    with torch.no_grad():
        for inputs, targets in test_loader:
            inputs = inputs.to(device)
            all_logits.append(model(inputs).cpu().numpy())
            all_targets.extend(targets.numpy().tolist())

    logits_np = np.concatenate(all_logits, axis=0)
    targets_np = np.array(all_targets, dtype=np.int64)
    probs_np = softmax_np(logits_np, temperature=temperature)
    preds_np = np.argmax(probs_np, axis=1)

    top1_acc = float(np.mean(preds_np == targets_np) * 100.0)
    sorted_desc = np.argsort(-probs_np, axis=1)
    top3_acc = float(np.mean([targets_np[i] in sorted_desc[i, :3] for i in range(len(targets_np))]) * 100.0)
    top5_acc = float(np.mean([targets_np[i] in sorted_desc[i, :5] for i in range(len(targets_np))]) * 100.0)

    prec_m, rec_m, f1_m, _ = precision_recall_fscore_support(targets_np, preds_np, average="macro", zero_division=0)
    _, _, f1_w, _ = precision_recall_fscore_support(targets_np, preds_np, average="weighted", zero_division=0)
    cal_stats = compute_ece_and_brier(probs_np, targets_np)

    report = classification_report(
        targets_np,
        preds_np,
        labels=list(range(len(classes))),
        target_names=classes,
        zero_division=0,
    )

    print(f"Model={model_type} | ImgSize={img_size} | T={temperature:.2f} | N={len(targets_np)}")
    print(f"Top-1={top1_acc:.2f}% | Top-3={top3_acc:.2f}% | Top-5={top5_acc:.2f}%")
    print(f"Macro F1={f1_m:.4f} | Weighted F1={f1_w:.4f} | ECE={cal_stats['ece']:.4f} | Brier={cal_stats['brier']:.4f}")
    print("\nPer-Class Report:\n", report)

    with open(os.path.join(output_dir, "classification_report.txt"), "w", encoding="utf-8") as f:
        f.write(
            f"Model: {model_type}\nImgSize: {img_size}\nTemperature: {temperature:.4f}\n"
            f"Top-1 Accuracy: {top1_acc:.2f}%\nTop-3 Accuracy: {top3_acc:.2f}%\nTop-5 Accuracy: {top5_acc:.2f}%\n"
            f"Macro Precision: {prec_m:.4f}\nMacro Recall: {rec_m:.4f}\nMacro F1: {f1_m:.4f}\nWeighted F1: {f1_w:.4f}\n"
            f"ECE: {cal_stats['ece']:.4f}\nBrier: {cal_stats['brier']:.4f}\n\n"
        )
        f.write(report)

    _, confused = save_confusion_matrix_plot(
        targets_np.tolist(),
        preds_np.tolist(),
        classes,
        os.path.join(output_dir, f"confusion_matrix_{model_type}.png"),
        model_type,
    )
    with open(os.path.join(output_dir, "eval_summary.json"), "w", encoding="utf-8") as f:
        json.dump({
            "model_type": model_type,
            "img_size": img_size,
            "temperature": temperature,
            "top1_accuracy": round(top1_acc, 2),
            "top3_accuracy": round(top3_acc, 2),
            "top5_accuracy": round(top5_acc, 2),
            "f1_macro": round(float(f1_m), 4),
            "f1_weighted": round(float(f1_w), 4),
            "calibration": cal_stats,
            "top_confused_pairs": confused,
        }, f, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate bird recognition checkpoint.")
    parser.add_argument("--checkpoint", type=str, required=True)
    parser.add_argument("--test_dir", type=str, required=True)
    parser.add_argument("--output_dir", type=str, default="./evaluation_results")
    args = parser.parse_args()
    evaluate_checkpoint(args.checkpoint, args.test_dir, args.output_dir)
