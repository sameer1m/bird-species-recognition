"""
Transfer Learning, Calibration & Evaluation Pipeline for BIRD VISION AI
=====================================================================
Implements:
1. Reproducible seeds and leakage-free dataset loading (using group-split
   train/val/test folders or SHA-256 deduplicated stratified splitting).
2. Realistic data augmentation & aspect-preserving evaluation preprocessing.
3. Class-imbalance handling via inverse-frequency CrossEntropyLoss weights.
4. Two-stage transfer learning:
   - Stage 1: Frozen backbone, train classification head with AdamW.
   - Stage 2: Unfreeze backbone with differential AdamW learning rates,
     CosineAnnealingLR scheduling, and early stopping on validation loss.
5. Best validation checkpoint selection & reload.
6. Validation Temperature Scaling calibration & threshold selection.
7. Held-out test evaluation (Top-1, Top-3, Top-5, Precision, Recall, Macro/Weighted F1,
   per-class metrics, top confused pairs, ECE, Brier score, and diagnostic plots).
"""

import argparse
from collections import Counter
import hashlib
import json
import os
import random
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import DataLoader, Subset
    import torchvision.transforms as transforms
    from torchvision.datasets import ImageFolder
    from sklearn.metrics import (
        classification_report,
        confusion_matrix,
        precision_recall_fscore_support,
    )
    TORCH_SKLEARN_READY = True
except ImportError as exc:
    TORCH_SKLEARN_READY = False
    print(f"Warning: Missing ML dependencies: {exc}")

from calibration import (
    compute_ece_and_brier,
    evaluate_threshold_sweep,
    fit_temperature,
    save_reliability_diagram,
    softmax_np,
)
from model import MODEL_INPUT_SIZES, build_model, get_inference_transforms, save_checkpoint


def set_seed(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    if TORCH_SKLEARN_READY:
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)


def get_data_transforms(img_size: int = 224) -> Tuple[Any, Any]:
    """
    Training augmentation + deterministic aspect-preserving eval preprocessing.
    Avoids hue shifts or destructive crops that distort diagnostic plumage colors.
    """
    train_transform = transforms.Compose([
        transforms.RandomResizedCrop(img_size, scale=(0.75, 1.0), ratio=(0.85, 1.15)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=12),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.12),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        transforms.RandomErasing(p=0.15, scale=(0.02, 0.10)),
    ])
    eval_transform = get_inference_transforms(img_size=img_size)
    return train_transform, eval_transform


def _file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def prepare_datasets(
    data_dir: str,
    train_transform: Any,
    eval_transform: Any,
    seed: int = 42,
) -> Tuple[Any, Any, Any, List[str], List[int]]:
    """
    Load pre-split train/val/test directories or create a deduplicated stratified split.
    Never duplicates validation or test images across splits.
    """
    if not os.path.exists(data_dir):
        raise FileNotFoundError(f"Dataset directory not found: {data_dir}")

    subdirs = {d for d in os.listdir(data_dir) if os.path.isdir(os.path.join(data_dir, d))}
    if {"train", "val", "test"}.issubset(subdirs):
        train_set = ImageFolder(os.path.join(data_dir, "train"), transform=train_transform)
        val_set = ImageFolder(os.path.join(data_dir, "val"), transform=eval_transform)
        test_set = ImageFolder(os.path.join(data_dir, "test"), transform=eval_transform)
        if train_set.classes != val_set.classes or train_set.classes != test_set.classes:
            raise ValueError("Train/Val/Test class folders do not match identically.")
        return train_set, val_set, test_set, train_set.classes, train_set.targets

    full_train = ImageFolder(data_dir, transform=train_transform)
    full_eval = ImageFolder(data_dir, transform=eval_transform)
    classes = full_train.classes

    seen_hashes = set()
    class_indices: Dict[int, List[int]] = {}
    for idx, (path, label) in enumerate(full_train.samples):
        h = _file_sha256(path)
        if h in seen_hashes:
            continue
        seen_hashes.add(h)
        class_indices.setdefault(label, []).append(idx)

    rng = np.random.default_rng(seed)
    train_idx, val_idx, test_idx = [], [], []
    train_targets: List[int] = []

    for label, idxs in sorted(class_indices.items()):
        idxs_arr = list(idxs)
        rng.shuffle(idxs_arr)
        n = len(idxs_arr)
        if n < 3:
            # Keep scarce classes in train only rather than fabricating val/test leakage
            train_idx.extend(idxs_arr)
            train_targets.extend([label] * len(idxs_arr))
            continue
        n_val = max(1, int(round(0.15 * n)))
        n_test = max(1, int(round(0.15 * n)))
        n_tr = n - n_val - n_test
        if n_tr < 1:
            n_tr = 1
            n_val = max(1, (n - 1) // 2)
            n_test = max(1, n - n_tr - n_val)
        train_idx.extend(idxs_arr[:n_tr])
        train_targets.extend([label] * n_tr)
        val_idx.extend(idxs_arr[n_tr : n_tr + n_val])
        test_idx.extend(idxs_arr[n_tr + n_val :])

    return (
        Subset(full_train, train_idx),
        Subset(full_eval, val_idx),
        Subset(full_eval, test_idx),
        classes,
        train_targets,
    )


def compute_class_weights(targets: List[int], num_classes: int) -> torch.Tensor:
    """Compute smoothed inverse-frequency class weights normalized to mean 1.0."""
    counts = Counter(targets)
    total = max(1, sum(counts.values()))
    weights = []
    for c in range(num_classes):
        cnt = max(1, counts.get(c, 1))
        weights.append(total / (num_classes * cnt))
    w_arr = np.array(weights, dtype=np.float32)
    w_arr = w_arr / np.mean(w_arr)
    return torch.tensor(w_arr, dtype=torch.float32)


def train_one_epoch(
    model: nn.Module,
    dataloader: DataLoader,
    criterion: nn.Module,
    optimizer: optim.Optimizer,
    device: torch.device,
    scaler: Optional[Any] = None,
) -> Tuple[float, float]:
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0

    use_amp = (device.type == "cuda") and (scaler is not None)
    for inputs, targets in dataloader:
        inputs, targets = inputs.to(device), targets.to(device)
        optimizer.zero_grad()

        if use_amp:
            with torch.amp.autocast("cuda"):
                outputs = model(inputs)
                loss = criterion(outputs, targets)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
        else:
            outputs = model(inputs)
            loss = criterion(outputs, targets)
            loss.backward()
            optimizer.step()

        running_loss += loss.item() * inputs.size(0)
        preds = torch.argmax(outputs, dim=1)
        correct += int(torch.sum(preds == targets).item())
        total += inputs.size(0)

    return running_loss / max(total, 1), (correct / max(total, 1)) * 100.0


def collect_logits_and_metrics(
    model: nn.Module,
    dataloader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    classes: List[str],
    temperature: float = 1.0,
) -> Dict[str, Any]:
    """Run deterministic inference on a split and compute comprehensive metrics + logits."""
    model.eval()
    running_loss = 0.0
    all_logits = []
    all_targets = []
    total = 0

    with torch.no_grad():
        for inputs, targets in dataloader:
            inputs, targets = inputs.to(device), targets.to(device)
            outputs = model(inputs)
            loss = criterion(outputs, targets)
            running_loss += loss.item() * inputs.size(0)
            all_logits.append(outputs.cpu().numpy())
            all_targets.extend(targets.cpu().numpy().tolist())
            total += inputs.size(0)

    logits_np = np.concatenate(all_logits, axis=0) if all_logits else np.zeros((0, len(classes)))
    targets_np = np.array(all_targets, dtype=np.int64)
    probs_np = softmax_np(logits_np, temperature=temperature)
    preds_np = np.argmax(probs_np, axis=1) if len(probs_np) else np.array([], dtype=np.int64)

    top1_acc = float(np.mean(preds_np == targets_np) * 100.0) if total > 0 else 0.0

    # Top-3 and Top-5 accuracy
    top3_correct = 0
    top5_correct = 0
    if total > 0:
        sorted_desc = np.argsort(-probs_np, axis=1)
        for i, t in enumerate(targets_np):
            if t in sorted_desc[i, : min(3, probs_np.shape[1])]:
                top3_correct += 1
            if t in sorted_desc[i, : min(5, probs_np.shape[1])]:
                top5_correct += 1

    top3_acc = (top3_correct / max(total, 1)) * 100.0
    top5_acc = (top5_correct / max(total, 1)) * 100.0

    prec_macro, rec_macro, f1_macro, _ = precision_recall_fscore_support(
        targets_np, preds_np, average="macro", zero_division=0
    )
    prec_w, rec_w, f1_w, _ = precision_recall_fscore_support(
        targets_np, preds_np, average="weighted", zero_division=0
    )

    return {
        "loss": round(running_loss / max(total, 1), 4),
        "top1_accuracy": round(top1_acc, 2),
        "top3_accuracy": round(top3_acc, 2),
        "top5_accuracy": round(top5_acc, 2),
        "precision_macro": round(float(prec_macro), 4),
        "recall_macro": round(float(rec_macro), 4),
        "f1_macro": round(float(f1_macro), 4),
        "precision_weighted": round(float(prec_w), 4),
        "recall_weighted": round(float(rec_w), 4),
        "f1_weighted": round(float(f1_w), 4),
        "logits": logits_np,
        "probs": probs_np,
        "all_preds": preds_np.tolist(),
        "all_targets": targets_np.tolist(),
    }


def set_backbone_trainable(model: nn.Module, model_name: str, mode: str) -> None:
    """
    Control layer freezing:
      mode='head': freeze backbone, train classifier head only.
      mode='partial': unfreeze upper backbone blocks + head.
      mode='all': unfreeze all layers.
    """
    if mode == "head":
        for p in model.parameters():
            p.requires_grad = False
        head = model.fc if model_name == "resnet50" else model.classifier
        for p in head.parameters():
            p.requires_grad = True
    elif mode == "partial":
        for p in model.parameters():
            p.requires_grad = False
        if model_name in ("efficientnet_b0", "efficientnet_b2"):
            # Unfreeze upper feature stages (blocks 4..8) + classifier
            for idx in range(4, len(model.features)):
                for p in model.features[idx].parameters():
                    p.requires_grad = True
            for p in model.classifier.parameters():
                p.requires_grad = True
        elif model_name == "mobilenet_v2":
            for idx in range(10, len(model.features)):
                for p in model.features[idx].parameters():
                    p.requires_grad = True
            for p in model.classifier.parameters():
                p.requires_grad = True
        elif model_name == "resnet50":
            for mod in (model.layer3, model.layer4, model.fc):
                for p in mod.parameters():
                    p.requires_grad = True
    else:
        for p in model.parameters():
            p.requires_grad = True


def build_differential_optimizer(
    model: nn.Module,
    model_name: str,
    lr_backbone: float,
    lr_head: float,
    weight_decay: float = 1e-2,
) -> optim.Optimizer:
    head_params = list((model.fc if model_name == "resnet50" else model.classifier).parameters())
    head_ids = {id(p) for p in head_params}
    backbone_params = [p for p in model.parameters() if p.requires_grad and id(p) not in head_ids]

    groups = []
    if backbone_params:
        groups.append({"params": backbone_params, "lr": lr_backbone})
    if head_params:
        groups.append({"params": [p for p in head_params if p.requires_grad], "lr": lr_head})
    return optim.AdamW(groups, weight_decay=weight_decay)


def save_training_curves(history: List[Dict[str, Any]], output_path: str, model_name: str) -> None:
    epochs = list(range(1, len(history) + 1))
    tr_loss = [h["train_loss"] for h in history]
    va_loss = [h["val_loss"] for h in history]
    tr_acc = [h["train_acc"] for h in history]
    va_acc = [h["val_acc"] for h in history]

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))
    axes[0].plot(epochs, tr_loss, marker="o", label="Train Loss", color="#2D6A4F")
    axes[0].plot(epochs, va_loss, marker="s", label="Val Loss", color="#D97706")
    axes[0].set_title(f"{model_name} — Loss Curve")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Cross-Entropy Loss")
    axes[0].grid(alpha=0.25)
    axes[0].legend()

    axes[1].plot(epochs, tr_acc, marker="o", label="Train Acc (%)", color="#2D6A4F")
    axes[1].plot(epochs, va_acc, marker="s", label="Val Top-1 Acc (%)", color="#1D4ED8")
    axes[1].set_title(f"{model_name} — Accuracy Curve")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Accuracy (%)")
    axes[1].grid(alpha=0.25)
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(output_path, dpi=220)
    plt.close()


def save_confusion_matrix_plot(
    targets: List[int],
    preds: List[int],
    classes: List[str],
    output_path: str,
    model_name: str,
) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
    cm = confusion_matrix(targets, preds, labels=list(range(len(classes))))
    fig, ax = plt.subplots(figsize=(13, 11))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Greens)
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ticks = np.arange(len(classes))
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xticklabels(classes, rotation=60, ha="right", fontsize=7.5)
    ax.set_yticklabels(classes, fontsize=7.5)
    ax.set_ylabel("True Species")
    ax.set_xlabel("Predicted Species")
    ax.set_title(f"{model_name} — Held-Out Test Confusion Matrix")
    plt.tight_layout()
    plt.savefig(output_path, dpi=220)
    plt.close()

    # Extract top confused species pairs
    confused_pairs = []
    for i in range(len(classes)):
        for j in range(len(classes)):
            if i != j and cm[i, j] > 0:
                confused_pairs.append({
                    "true_species": classes[i],
                    "predicted_species": classes[j],
                    "count": int(cm[i, j]),
                })
    confused_pairs.sort(key=lambda x: x["count"], reverse=True)
    return cm, confused_pairs[:15]


def train_and_evaluate(
    data_dir: str = os.path.join("data", "indian_birds_splits"),
    model_name: str = "efficientnet_b0",
    epochs_head: int = 6,
    epochs_fine_tune: int = 12,
    batch_size: int = 16,
    lr_head: float = 1.5e-3,
    lr_fine_tune: float = 2e-4,
    patience: int = 4,
    unfreeze_mode: str = "all",
    output_dir: str = "./models",
    reports_dir: str = "./reports",
    seed: int = 42,
) -> Dict[str, Any]:
    if not TORCH_SKLEARN_READY:
        raise RuntimeError("PyTorch and scikit-learn are required for training.")

    set_seed(seed)
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)

    img_size = MODEL_INPUT_SIZES.get(model_name, 224)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    scaler = torch.amp.GradScaler("cuda") if device.type == "cuda" else None

    print("=" * 72, flush=True)
    print(f"BIRD VISION AI Training | Model={model_name} | ImgSize={img_size} | Device={device}", flush=True)
    print("=" * 72, flush=True)

    train_tf, eval_tf = get_data_transforms(img_size=img_size)
    train_set, val_set, test_set, classes, train_targets = prepare_datasets(
        data_dir=data_dir,
        train_transform=train_tf,
        eval_transform=eval_tf,
        seed=seed,
    )
    print(f"Splits: Train={len(train_set)}, Val={len(val_set)}, Test={len(test_set)}, Classes={len(classes)}", flush=True)

    train_loader = DataLoader(train_set, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_set, batch_size=batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_set, batch_size=batch_size, shuffle=False, num_workers=0)

    class_weights = compute_class_weights(train_targets, len(classes)).to(device)
    train_criterion = nn.CrossEntropyLoss(weight=class_weights, label_smoothing=0.05)
    eval_criterion = nn.CrossEntropyLoss()

    model = build_model(model_name=model_name, num_classes=len(classes), pretrained=True, dropout_rate=0.3).to(device)

    history: List[Dict[str, Any]] = []
    best_val_score = -1.0
    best_val_loss = float("inf")
    best_epoch = 0
    ckpt_path = os.path.join(output_dir, f"{model_name}_indian_birds.pth")

    # -------------------------------------------------------------------------
    # STAGE 1: Train Classification Head (Backbone Frozen)
    # -------------------------------------------------------------------------
    set_backbone_trainable(model, model_name, "head")
    opt_head = optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=lr_head, weight_decay=1e-2)
    sched_head = optim.lr_scheduler.CosineAnnealingLR(opt_head, T_max=max(1, epochs_head))

    print(f"\n--- Stage 1: Head Training ({epochs_head} epochs) ---", flush=True)
    for ep in range(1, epochs_head + 1):
        t0 = time.time()
        tr_loss, tr_acc = train_one_epoch(model, train_loader, train_criterion, opt_head, device, scaler)
        sched_head.step()
        val_res = collect_logits_and_metrics(model, val_loader, eval_criterion, device, classes)
        history.append({"stage": 1, "train_loss": tr_loss, "train_acc": tr_acc, "val_loss": val_res["loss"], "val_acc": val_res["top1_accuracy"], "val_f1": val_res["f1_macro"]})
        print(
            f"  [S1 {ep}/{epochs_head}] ({time.time() - t0:.1f}s) | "
            f"Train Loss={tr_loss:.4f} Acc={tr_acc:.2f}% | "
            f"Val Loss={val_res['loss']:.4f} Top-1={val_res['top1_accuracy']:.2f}% F1={val_res['f1_macro']:.4f}",
            flush=True,
        )
        if val_res["f1_macro"] > best_val_score or (val_res["f1_macro"] == best_val_score and val_res["loss"] < best_val_loss):
            best_val_score = val_res["f1_macro"]
            best_val_loss = val_res["loss"]
            best_epoch = len(history)
            save_checkpoint(model, classes, ckpt_path, epoch=best_epoch, metrics={"val_f1_macro": val_res["f1_macro"], "val_top1": val_res["top1_accuracy"]}, img_size=img_size)

    # -------------------------------------------------------------------------
    # STAGE 2: Fine-Tune Backbone with Differential LR + Early Stopping
    # -------------------------------------------------------------------------
    set_backbone_trainable(model, model_name, unfreeze_mode)
    opt_fine = build_differential_optimizer(model, model_name, lr_backbone=lr_fine_tune, lr_head=lr_fine_tune * 2.5, weight_decay=1e-2)
    sched_fine = optim.lr_scheduler.CosineAnnealingLR(opt_fine, T_max=max(1, epochs_fine_tune))

    no_improve_epochs = 0
    print(f"\n--- Stage 2: Fine-Tuning ({epochs_fine_tune} epochs, mode={unfreeze_mode}, patience={patience}) ---", flush=True)
    for ep in range(1, epochs_fine_tune + 1):
        t0 = time.time()
        tr_loss, tr_acc = train_one_epoch(model, train_loader, train_criterion, opt_fine, device, scaler)
        sched_fine.step()
        val_res = collect_logits_and_metrics(model, val_loader, eval_criterion, device, classes)
        history.append({"stage": 2, "train_loss": tr_loss, "train_acc": tr_acc, "val_loss": val_res["loss"], "val_acc": val_res["top1_accuracy"], "val_f1": val_res["f1_macro"]})
        print(
            f"  [S2 {ep}/{epochs_fine_tune}] ({time.time() - t0:.1f}s) | "
            f"Train Loss={tr_loss:.4f} Acc={tr_acc:.2f}% | "
            f"Val Loss={val_res['loss']:.4f} Top-1={val_res['top1_accuracy']:.2f}% Top-3={val_res['top3_accuracy']:.2f}% F1={val_res['f1_macro']:.4f}",
            flush=True,
        )

        improved = (val_res["f1_macro"] > best_val_score) or (
            abs(val_res["f1_macro"] - best_val_score) < 1e-4 and val_res["loss"] < best_val_loss
        )
        if improved:
            best_val_score = val_res["f1_macro"]
            best_val_loss = val_res["loss"]
            best_epoch = len(history)
            no_improve_epochs = 0
            save_checkpoint(model, classes, ckpt_path, epoch=best_epoch, metrics={"val_f1_macro": val_res["f1_macro"], "val_top1": val_res["top1_accuracy"]}, img_size=img_size)
        else:
            no_improve_epochs += 1
            if no_improve_epochs >= patience:
                print(f"  Early stopping triggered after {ep} fine-tuning epochs (best epoch={best_epoch}).", flush=True)
                break

    # -------------------------------------------------------------------------
    # STAGE 3: Reload Best Validation Checkpoint, Calibrate & Evaluate Held-Out Test
    # -------------------------------------------------------------------------
    best_ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    model.load_state_dict(best_ckpt["state_dict"])
    model.eval()

    # Calibration on Validation Split
    val_best = collect_logits_and_metrics(model, val_loader, eval_criterion, device, classes, temperature=1.0)
    val_logits = val_best["logits"]
    val_targets = np.array(val_best["all_targets"], dtype=np.int64)
    fitted_temp = fit_temperature(val_logits, val_targets)

    val_probs_uncal = softmax_np(val_logits, temperature=1.0)
    val_probs_cal = softmax_np(val_logits, temperature=fitted_temp)
    val_ece_uncal = compute_ece_and_brier(val_probs_uncal, val_targets)
    val_ece_cal = compute_ece_and_brier(val_probs_cal, val_targets)

    threshold_sweep, recommended_threshold = evaluate_threshold_sweep(val_probs_cal, val_targets)

    # Re-save best checkpoint with fitted temperature & recommended threshold
    save_checkpoint(
        model=model,
        classes=classes,
        filepath=ckpt_path,
        epoch=best_epoch,
        metrics={"val_f1_macro": val_best["f1_macro"], "val_top1": val_best["top1_accuracy"], "val_ece": val_ece_cal["ece"]},
        temperature=fitted_temp,
        img_size=img_size,
        recommended_threshold=recommended_threshold,
    )

    # Held-Out Test Set Evaluation (Untouched until now)
    test_uncal = collect_logits_and_metrics(model, test_loader, eval_criterion, device, classes, temperature=1.0)
    test_cal = collect_logits_and_metrics(model, test_loader, eval_criterion, device, classes, temperature=fitted_temp)
    test_targets = np.array(test_cal["all_targets"], dtype=np.int64)
    test_ece_uncal = compute_ece_and_brier(test_uncal["probs"], test_targets)
    test_ece_cal = compute_ece_and_brier(test_cal["probs"], test_targets)

    cls_report_dict = classification_report(
        test_cal["all_targets"],
        test_cal["all_preds"],
        labels=list(range(len(classes))),
        target_names=classes,
        output_dict=True,
        zero_division=0,
    )

    # Selective accuracy on Test at recommended threshold
    test_confs = np.max(test_cal["probs"], axis=1)
    test_preds = np.array(test_cal["all_preds"], dtype=np.int64)
    accepted_mask = test_confs >= recommended_threshold
    test_coverage = float(np.mean(accepted_mask)) if len(test_confs) else 0.0
    test_sel_acc = float(np.mean(test_preds[accepted_mask] == test_targets[accepted_mask]) * 100.0) if np.any(accepted_mask) else 0.0

    # Save Visual Artifacts
    curves_path = os.path.join(reports_dir, f"curves_{model_name}.png")
    cm_path = os.path.join(reports_dir, f"confusion_matrix_{model_name}.png")
    cal_path = os.path.join(reports_dir, f"calibration_{model_name}.png")
    eval_json_path = os.path.join(reports_dir, f"eval_{model_name}.json")

    save_training_curves(history, curves_path, model_name)
    _, confused_pairs = save_confusion_matrix_plot(test_cal["all_targets"], test_cal["all_preds"], classes, cm_path, model_name)
    save_reliability_diagram(test_ece_uncal, test_ece_cal, fitted_temp, cal_path)

    eval_summary = {
        "model_name": model_name,
        "checkpoint_path": ckpt_path,
        "img_size": img_size,
        "best_epoch": best_epoch,
        "num_classes": len(classes),
        "classes": classes,
        "split_sizes": {"train": len(train_set), "val": len(val_set), "test": len(test_set)},
        "calibration": {
            "fitted_temperature": fitted_temp,
            "recommended_threshold": recommended_threshold,
            "val_ece_before": val_ece_uncal["ece"],
            "val_ece_after": val_ece_cal["ece"],
            "test_ece_before": test_ece_uncal["ece"],
            "test_ece_after": test_ece_cal["ece"],
            "test_brier_before": test_ece_uncal["brier"],
            "test_brier_after": test_ece_cal["brier"],
            "test_mean_conf_correct": test_ece_cal["mean_conf_correct"],
            "test_mean_conf_incorrect": test_ece_cal["mean_conf_incorrect"],
            "val_threshold_sweep": threshold_sweep,
        },
        "validation_metrics": {
            "loss": val_best["loss"],
            "top1_accuracy": val_best["top1_accuracy"],
            "top3_accuracy": val_best["top3_accuracy"],
            "f1_macro": val_best["f1_macro"],
            "f1_weighted": val_best["f1_weighted"],
        },
        "test_metrics": {
            "loss": test_cal["loss"],
            "top1_accuracy": test_cal["top1_accuracy"],
            "top3_accuracy": test_cal["top3_accuracy"],
            "top5_accuracy": test_cal["top5_accuracy"],
            "precision_macro": test_cal["precision_macro"],
            "recall_macro": test_cal["recall_macro"],
            "f1_macro": test_cal["f1_macro"],
            "precision_weighted": test_cal["precision_weighted"],
            "recall_weighted": test_cal["recall_weighted"],
            "f1_weighted": test_cal["f1_weighted"],
            "selective_coverage_at_threshold": round(test_coverage, 4),
            "selective_accuracy_at_threshold": round(test_sel_acc, 2),
        },
        "top_confused_pairs": confused_pairs,
        "per_class_report": {
            sp: {
                "precision": round(cls_report_dict[sp]["precision"], 4),
                "recall": round(cls_report_dict[sp]["recall"], 4),
                "f1_score": round(cls_report_dict[sp]["f1-score"], 4),
                "support": int(cls_report_dict[sp]["support"]),
            }
            for sp in classes if sp in cls_report_dict
        },
        "training_history": history,
        "artifacts": {
            "curves_plot": curves_path,
            "confusion_matrix_plot": cm_path,
            "calibration_plot": cal_path,
        },
    }

    with open(eval_json_path, "w", encoding="utf-8") as f:
        json.dump(eval_summary, f, indent=2)

    print("\n" + "=" * 72, flush=True)
    print(f"HELD-OUT TEST RESULTS ({model_name})", flush=True)
    print(f"  Top-1 Accuracy : {test_cal['top1_accuracy']:.2f}%", flush=True)
    print(f"  Top-3 Accuracy : {test_cal['top3_accuracy']:.2f}%", flush=True)
    print(f"  Macro F1       : {test_cal['f1_macro']:.4f} | Weighted F1: {test_cal['f1_weighted']:.4f}", flush=True)
    print(f"  Temperature T  : {fitted_temp:.4f} | Test ECE: {test_ece_uncal['ece']:.4f} -> {test_ece_cal['ece']:.4f}", flush=True)
    print(f"  Threshold {recommended_threshold:.2f} : Selective Acc={test_sel_acc:.2f}% at Coverage={test_coverage*100:.1f}%", flush=True)
    print(f"  Saved report   : {eval_json_path}", flush=True)
    print("=" * 72, flush=True)
    return eval_summary


def main():
    parser = argparse.ArgumentParser(description="Train and evaluate Bird Vision AI models.")
    parser.add_argument("--data_dir", type=str, default=os.path.join("data", "indian_birds_splits"))
    parser.add_argument("--models", nargs="+", default=["efficientnet_b0"], choices=["efficientnet_b0", "efficientnet_b2", "mobilenet_v2", "resnet50"])
    parser.add_argument("--epochs_head", type=int, default=6)
    parser.add_argument("--epochs_fine_tune", type=int, default=12)
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--lr_head", type=float, default=1.5e-3)
    parser.add_argument("--lr_fine_tune", type=float, default=2e-4)
    parser.add_argument("--patience", type=int, default=4)
    parser.add_argument("--unfreeze_mode", type=str, default="all", choices=["all", "partial"])
    parser.add_argument("--output_dir", type=str, default="./models")
    parser.add_argument("--reports_dir", type=str, default="./reports")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    summaries = []
    for m_name in args.models:
        res = train_and_evaluate(
            data_dir=args.data_dir,
            model_name=m_name,
            epochs_head=args.epochs_head,
            epochs_fine_tune=args.epochs_fine_tune,
            batch_size=args.batch_size,
            lr_head=args.lr_head,
            lr_fine_tune=args.lr_fine_tune,
            patience=args.patience,
            unfreeze_mode=args.unfreeze_mode,
            output_dir=args.output_dir,
            reports_dir=args.reports_dir,
            seed=args.seed,
        )
        summaries.append(res)

    if summaries:
        # Select winner strictly by validation Macro-F1 (tie-break: lower val loss)
        winner = max(summaries, key=lambda s: (s["validation_metrics"]["f1_macro"], -s["validation_metrics"]["loss"]))
        best_meta = {
            "model_name": winner["model_name"],
            "checkpoint_path": winner["checkpoint_path"],
            "img_size": winner["img_size"],
            "temperature": winner["calibration"]["fitted_temperature"],
            "recommended_threshold": winner["calibration"]["recommended_threshold"],
            "validation_metrics": winner["validation_metrics"],
            "test_metrics": winner["test_metrics"],
            "benchmark_comparison": [
                {
                    "model_name": s["model_name"],
                    "val_top1": s["validation_metrics"]["top1_accuracy"],
                    "val_f1_macro": s["validation_metrics"]["f1_macro"],
                    "test_top1": s["test_metrics"]["top1_accuracy"],
                    "test_top3": s["test_metrics"]["top3_accuracy"],
                    "test_f1_macro": s["test_metrics"]["f1_macro"],
                    "test_ece_after": s["calibration"]["test_ece_after"],
                }
                for s in summaries
            ],
        }
        meta_path = os.path.join(args.output_dir, "best_model_meta.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(best_meta, f, indent=2)
        print(f"\nBenchmark winner (selected on validation): {winner['model_name']} -> {meta_path}", flush=True)


if __name__ == "__main__":
    main()
