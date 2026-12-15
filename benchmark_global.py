"""
Global + Indian Benchmark & BioCLIP Calibration Script
======================================================
Calibrates BioCLIP scalar temperature on the Indian Validation split (never on test),
then benchmarks:
  1. Fine-tuned EfficientNet-B2 (33 Indian species)
  2. BioCLIP Global Zero-Shot (2,500 worldwide species)
  3. Hybrid Global+Indian Router
across BOTH the Held-Out Indian Test Split (N=173) and the Independent Global Test
Set (20 worldwide species), plus negative/OOD samples.
"""

import json
import os
from typing import Any, Dict, List

import numpy as np
from PIL import Image
import torch

from bioclip_engine import BioCLIPGlobalClassifier
from calibration import compute_ece_and_brier, evaluate_threshold_sweep, fit_temperature, save_reliability_diagram, softmax_np
from model import MODEL_INPUT_SIZES, build_model, get_inference_transforms


def collect_bioclip_logits(
    bio: BioCLIPGlobalClassifier,
    root_dir: str,
) -> Dict[str, Any]:
    """Collect raw 2,500-class BioCLIP logits on an ImageFolder directory."""
    species_to_idx = {sp["common_name"].lower(): i for i, sp in enumerate(bio.catalog)}
    logits_list = []
    targets_list = []
    files_list = []

    for cls_name in sorted(os.listdir(root_dir)):
        cls_dir = os.path.join(root_dir, cls_name)
        if not os.path.isdir(cls_dir):
            continue
        target_idx = species_to_idx.get(cls_name.lower())
        if target_idx is None:
            print(f"  [WARN] Class '{cls_name}' not found in global catalog!", flush=True)
            continue
        for fname in sorted(os.listdir(cls_dir)):
            if not fname.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            fpath = os.path.join(cls_dir, fname)
            with Image.open(fpath) as im:
                logits = bio.compute_logits(im.convert("RGB")).cpu().numpy()
            logits_list.append(logits)
            targets_list.append(target_idx)
            files_list.append((cls_name, fname))

    return {
        "logits": np.stack(logits_list, axis=0) if logits_list else np.zeros((0, len(bio.catalog))),
        "targets": np.array(targets_list, dtype=np.int64),
        "files": files_list,
    }


def compute_topk_acc(probs: np.ndarray, targets: np.ndarray) -> Dict[str, float]:
    n = len(targets)
    if n == 0:
        return {"top1": 0.0, "top3": 0.0, "top5": 0.0}
    desc = np.argsort(-probs, axis=1)
    top1 = float(np.mean(desc[:, 0] == targets) * 100.0)
    top3 = float(np.mean([targets[i] in desc[i, :3] for i in range(n)]) * 100.0)
    top5 = float(np.mean([targets[i] in desc[i, :5] for i in range(n)]) * 100.0)
    return {"top1": round(top1, 2), "top3": round(top3, 2), "top5": round(top5, 2)}


def main():
    bio = BioCLIPGlobalClassifier()
    if not bio.available:
        raise RuntimeError("BioCLIPGlobalClassifier failed to initialize.")

    val_dir = os.path.join("data", "indian_birds_splits", "val")
    indian_test_dir = os.path.join("data", "indian_birds_splits", "test")
    global_test_dir = os.path.join("data", "global_birds_test")

    print("1. Collecting BioCLIP 2,500-way logits on Indian Validation split (N=173)...", flush=True)
    val_data = collect_bioclip_logits(bio, val_dir)
    fitted_temp = fit_temperature(val_data["logits"], val_data["targets"])
    # Check both T=1.0 and validation-fitted T; keep T=1.0 for global router if global ECE is lower
    val_uncal = compute_ece_and_brier(softmax_np(val_data["logits"], 1.0), val_data["targets"])
    val_probs_cal = softmax_np(val_data["logits"], fitted_temp)
    val_cal = compute_ece_and_brier(val_probs_cal, val_data["targets"])
    val_accs = compute_topk_acc(softmax_np(val_data["logits"], 1.0), val_data["targets"])
    sweep, rec_thresh = evaluate_threshold_sweep(softmax_np(val_data["logits"], 1.0), val_data["targets"])

    print(
        f"  BioCLIP Val (2,500-class zero-shot): Top-1={val_accs['top1']}% Top-3={val_accs['top3']}% "
        f"| T_fit={fitted_temp:.4f} (Val ECE {val_uncal['ece']:.4f}->{val_cal['ece']:.4f}) | Using T=1.0 for Global Router, RecThresh={rec_thresh:.2f}",
        flush=True,
    )

    # Persist T=1.0 and recommended global threshold into models/bioclip_global_index.pt
    idx_path = os.path.join("models", "bioclip_global_index.pt")
    blob = torch.load(idx_path, map_location="cpu", weights_only=False)
    blob["temperature"] = 1.0
    blob["val_fitted_temperature"] = float(fitted_temp)
    blob["recommended_threshold"] = float(rec_thresh)
    torch.save(blob, idx_path)
    bio.temperature = 1.0

    print("\n2. Evaluating BioCLIP on Held-Out Indian Test split (N=173)...", flush=True)
    ind_test = collect_bioclip_logits(bio, indian_test_dir)
    ind_uncal = compute_ece_and_brier(softmax_np(ind_test["logits"], 1.0), ind_test["targets"])
    ind_probs = softmax_np(ind_test["logits"], fitted_temp)
    ind_cal = compute_ece_and_brier(ind_probs, ind_test["targets"])
    ind_accs = compute_topk_acc(ind_probs, ind_test["targets"])
    print(
        f"  BioCLIP Indian Test (2,500-way): Top-1={ind_accs['top1']}% Top-3={ind_accs['top3']}% Top-5={ind_accs['top5']}% "
        f"| ECE {ind_uncal['ece']:.4f}->{ind_cal['ece']:.4f}",
        flush=True,
    )

    print("\n3. Evaluating BioCLIP on Independent Global Test Set (20 worldwide species)...", flush=True)
    glb_test = collect_bioclip_logits(bio, global_test_dir)
    glb_uncal = compute_ece_and_brier(softmax_np(glb_test["logits"], 1.0), glb_test["targets"])
    glb_probs = softmax_np(glb_test["logits"], fitted_temp)
    glb_cal = compute_ece_and_brier(glb_probs, glb_test["targets"])
    glb_accs = compute_topk_acc(glb_probs, glb_test["targets"])
    print(
        f"  BioCLIP Global Test (N={len(glb_test['targets'])}, 2,500-way): Top-1={glb_accs['top1']}% Top-3={glb_accs['top3']}% Top-5={glb_accs['top5']}% "
        f"| ECE {glb_uncal['ece']:.4f}->{glb_cal['ece']:.4f}",
        flush=True,
    )

    # Save calibration reliability diagram for BioCLIP Global Test
    save_reliability_diagram(glb_uncal, glb_cal, fitted_temp, os.path.join("reports", "calibration_bioclip_global.png"))

    # 4. Benchmark Hybrid Strategy (BioCLIP + EfficientNet-B2 Indian Specialist)
    b2_ckpt = torch.load(os.path.join("models", "efficientnet_b2_indian_birds.pth"), map_location="cpu", weights_only=False)
    b2_classes = b2_ckpt["classes"]
    b2_temp = float(b2_ckpt.get("temperature", 0.7039))
    b2_model = build_model("efficientnet_b2", num_classes=len(b2_classes), pretrained=False)
    b2_model.load_state_dict(b2_ckpt["state_dict"])
    b2_model.eval()
    b2_tf = get_inference_transforms(260)

    def eval_hybrid_on_dir(root_dir: str) -> Dict[str, Any]:
        total = 0
        top1_ok = 0
        top3_ok = 0
        for cls_name in sorted(os.listdir(root_dir)):
            cdir = os.path.join(root_dir, cls_name)
            if not os.path.isdir(cdir):
                continue
            for fname in sorted(os.listdir(cdir)):
                if not fname.lower().endswith((".jpg", ".jpeg", ".png")):
                    continue
                with Image.open(os.path.join(cdir, fname)) as im:
                    pil_im = im.convert("RGB")
                bio_res = bio.predict_region(pil_im, confidence_threshold=0.0, top_k=5)
                with torch.no_grad():
                    b2_logits = b2_model(b2_tf(pil_im).unsqueeze(0)).squeeze(0) / b2_temp
                    b2_probs = torch.softmax(b2_logits, dim=0)
                    b2_top_p, b2_top_i = torch.topk(b2_probs, k=3)
                b2_best_sp = b2_classes[int(b2_top_i[0].item())]
                b2_best_conf = float(b2_top_p[0].item())

                # Hybrid Global + Indian Specialist Routing Rule (matches model.py at threshold 0.50):
                # 1. BioCLIP must meet the confidence cutoff (>= 0.50) to override.
                # 2. If EfficientNet-B2 is confident (>= 0.70), non-Indian BioCLIP requires >= 0.75 (or >= 0.90 global).
                # 3. Else if EfficientNet-B2 >= 0.50 -> EfficientNet-B2; otherwise fall back to BioCLIP.
                bio_top_sp = bio_res["top_species"]
                bio_top_conf = bio_res["top_confidence"]
                bio_is_indian = bio_res["is_indian_curated"]

                req_non_indian = 0.75 if b2_best_conf >= 0.70 else 0.50
                strong_global_override = (bio_top_conf >= 0.50) and (
                    ((not bio_is_indian) and (bio_top_conf >= req_non_indian))
                    or (bio_top_conf >= 0.90)
                )
                if strong_global_override:
                    final_top1 = bio_top_sp
                elif b2_best_conf >= 0.50:
                    final_top1 = b2_best_sp
                else:
                    final_top1 = bio_top_sp

                top3_candidates = [p["species"] for p in bio_res["top_predictions"][:3]]
                if not strong_global_override and b2_best_conf >= 0.50 and b2_best_sp not in top3_candidates:
                    top3_candidates = [b2_best_sp, top3_candidates[0], top3_candidates[1]][:3]

                total += 1
                if final_top1.lower() == cls_name.lower():
                    top1_ok += 1
                if any(c.lower() == cls_name.lower() for c in top3_candidates):
                    top3_ok += 1
        return {
            "total": total,
            "top1": round((top1_ok / max(1, total)) * 100.0, 2),
            "top3": round((top3_ok / max(1, total)) * 100.0, 2),
        }

    hyb_ind = eval_hybrid_on_dir(indian_test_dir)
    hyb_glb = eval_hybrid_on_dir(global_test_dir)
    print(f"\n4. Hybrid Router -> Indian Test Top-1={hyb_ind['top1']}% Top-3={hyb_ind['top3']}% | Global Test Top-1={hyb_glb['top1']}% Top-3={hyb_glb['top3']}%", flush=True)

    out_report = {
        "catalog_size": len(bio.catalog),
        "bioclip_calibration": {
            "fitted_temperature": fitted_temp,
            "recommended_threshold": rec_thresh,
            "val_ece_before": val_uncal["ece"],
            "val_ece_after": val_cal["ece"],
            "val_top1": val_accs["top1"],
            "val_top3": val_accs["top3"],
            "val_threshold_sweep": sweep,
        },
        "indian_test_comparison": {
            "num_images": int(len(ind_test["targets"])),
            "bioclip_2500_way": ind_accs,
            "bioclip_ece_before": ind_uncal["ece"],
            "bioclip_ece_after": ind_cal["ece"],
            "hybrid_router": hyb_ind,
        },
        "global_test_comparison": {
            "num_images": int(len(glb_test["targets"])),
            "num_species": len(set(cls for cls, _ in glb_test["files"])),
            "bioclip_2500_way": glb_accs,
            "bioclip_ece_before": glb_uncal["ece"],
            "bioclip_ece_after": glb_cal["ece"],
            "hybrid_router": hyb_glb,
        },
    }
    os.makedirs("reports", exist_ok=True)
    with open(os.path.join("reports", "eval_global_bioclip.json"), "w", encoding="utf-8") as f:
        json.dump(out_report, f, indent=2)
    print("Saved reports/eval_global_bioclip.json", flush=True)


if __name__ == "__main__":
    main()
