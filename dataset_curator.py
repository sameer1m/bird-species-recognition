"""
Legitimate Open-License Indian Bird Dataset Curator & Quality Auditor
=====================================================================
Fetches Research-Grade, explicitly open-licensed (CC0, CC-BY, CC-BY-SA)
photographs from iNaturalist for all 33 Indian bird species in species_data.py,
records full attribution/license provenance, removes exact/near-duplicates and
corrupted/low-resolution images, optionally crops Stage 1 bird bounding boxes,
and performs a strictly leakage-free group-aware stratified 70/15/15 split.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import hashlib
import json
import os
import shutil
import time
from typing import Any, Dict, List, Optional, Set, Tuple
import urllib.parse
import urllib.request

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageOps

from model import BirdDetector, TORCH_AVAILABLE
from species_data import INDIAN_BIRDS_DATABASE


ALLOWED_LICENSES = {"cc0", "cc-by", "cc-by-sa"}
USER_AGENT = "BirdVisionAI-ResearchDataset/1.0 (Academic Project)"


def compute_sha256(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(img: Image.Image, hash_size: int = 8) -> int:
    """Compute 64-bit difference hash for near-duplicate detection."""
    gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.BILINEAR)
    pixels = np.asarray(gray, dtype=np.int16)
    diff = pixels[:, 1:] > pixels[:, :-1]
    val = 0
    for bit in diff.flatten():
        val = (val << 1) | int(bool(bit))
    return val


def hamming_distance(h1: int, h2: int) -> int:
    return (h1 ^ h2).bit_count()


def fetch_inat_candidates(
    scientific_name: str,
    target_count: int = 40,
    max_pages: int = 2,
) -> List[Dict[str, Any]]:
    """Query iNaturalist for Research-Grade open-license photos with unique observers."""
    candidates: List[Dict[str, Any]] = []
    seen_users: Set[int] = set()
    seen_obs: Set[int] = set()

    for page in range(1, max_pages + 1):
        if len(candidates) >= target_count:
            break
        params = urllib.parse.urlencode({
            "taxon_name": scientific_name,
            "quality_grade": "research",
            "photo_license": "cc0,cc-by,cc-by-sa",
            "photos": "true",
            "per_page": 100,
            "page": page,
            "order_by": "votes",
        })
        url = f"https://api.inaturalist.org/v1/observations?{params}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            print(f"  [WARN] iNaturalist query failed for {scientific_name} page {page}: {exc}")
            break

        results = payload.get("results", [])
        if not results:
            break

        for obs in results:
            obs_id = obs.get("id")
            user_obj = obs.get("user") or {}
            user_id = user_obj.get("id")
            if not obs_id or not user_id:
                continue
            if obs_id in seen_obs or user_id in seen_users:
                continue

            for ph in obs.get("photos", []):
                lic = (ph.get("license_code") or "").lower()
                if lic not in ALLOWED_LICENSES:
                    continue
                photo_url = ph.get("url") or ""
                if not photo_url:
                    continue
                # Request medium resolution (500px longest side) cleanly
                med_url = photo_url.replace("square.", "medium.")
                candidates.append({
                    "observation_id": int(obs_id),
                    "user_id": int(user_id),
                    "observer_login": user_obj.get("login", f"user_{user_id}"),
                    "photo_id": int(ph.get("id", 0)),
                    "license_code": lic,
                    "attribution": ph.get("attribution") or f"iNaturalist user {user_obj.get('login', user_id)} ({lic})",
                    "url": med_url,
                })
                seen_obs.add(int(obs_id))
                seen_users.add(int(user_id))
                break

            if len(candidates) >= target_count:
                break

        time.sleep(0.15)

    return candidates


def download_one(item: Dict[str, Any], out_dir: str) -> Optional[Dict[str, Any]]:
    os.makedirs(out_dir, exist_ok=True)
    fname = f"inat_{item['observation_id']}_{item['photo_id']}.jpg"
    fpath = os.path.join(out_dir, fname)

    if not os.path.exists(fpath):
        try:
            req = urllib.request.Request(item["url"], headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read()
            with open(fpath, "wb") as f:
                f.write(raw)
        except Exception:
            if os.path.exists(fpath):
                os.remove(fpath)
            return None

    item_copy = dict(item)
    item_copy["local_path"] = fpath
    item_copy["filename"] = fname
    return item_copy


def crop_with_detector(
    img: Image.Image,
    detector: Optional[BirdDetector],
    min_score: float = 0.35,
    pad_ratio: float = 0.14,
) -> Tuple[Image.Image, bool, float, Optional[List[float]]]:
    """Use Stage 1 BirdDetector to crop primary bird bounding box if reliably detected."""
    if detector is None or not detector.available:
        return img, False, 0.0, None

    det = detector.detect(img, confirm_threshold=min_score, uncertain_threshold=0.15)
    boxes = det.get("bird_boxes", [])
    if not boxes:
        return img, False, float(det.get("max_bird_score", 0.0)), None

    # Choose highest-scoring bird box covering a non-trivial region
    best = max(boxes, key=lambda b: b["score"])
    x1, y1, x2, y2 = best["box"]
    w, h = img.size
    bw, bh = max(1.0, x2 - x1), max(1.0, y2 - y1)
    if (bw * bh) / max(1.0, w * h) < 0.02:
        return img, False, float(best["score"]), best["box"]

    px, py = bw * pad_ratio, bh * pad_ratio
    cx1 = max(0, int(round(x1 - px)))
    cy1 = max(0, int(round(y1 - py)))
    cx2 = min(w, int(round(x2 + px)))
    cy2 = min(h, int(round(y2 + py)))
    if cx2 - cx1 < 64 or cy2 - cy1 < 64:
        return img, False, float(best["score"]), best["box"]

    return img.crop((cx1, cy1, cx2, cy2)), True, float(best["score"]), best["box"]


def curate_and_split(
    raw_root: str = os.path.join("data", "indian_birds_raw"),
    split_root: str = os.path.join("data", "indian_birds_splits"),
    manifest_path: str = os.path.join("data", "dataset_manifest.csv"),
    report_path: str = os.path.join("reports", "DATASET_ANALYSIS_REPORT.md"),
    dist_plot_path: str = os.path.join("reports", "class_distribution.png"),
    target_per_species: int = 45,
    seed: int = 42,
) -> None:
    os.makedirs(raw_root, exist_ok=True)
    os.makedirs(os.path.dirname(report_path), exist_ok=True)

    species_list = sorted(INDIAN_BIRDS_DATABASE.keys())
    print(f"Curating open-license Research-Grade dataset for {len(species_list)} Indian bird species (target={target_per_species}/species)...")

    all_downloaded: List[Dict[str, Any]] = []
    for sp_idx, sp_name in enumerate(species_list, start=1):
        sci_name = INDIAN_BIRDS_DATABASE[sp_name]["scientific_name"]
        sp_raw_dir = os.path.join(raw_root, sp_name)

        # If already downloaded enough locally, inspect metadata cache if present
        meta_cache = os.path.join(sp_raw_dir, "_metadata.json")
        if os.path.exists(meta_cache):
            with open(meta_cache, "r", encoding="utf-8") as f:
                cached = json.load(f)
            valid_cached = [c for c in cached if os.path.exists(c.get("local_path", ""))]
            if len(valid_cached) >= min(target_per_species, 30):
                for c in valid_cached:
                    c["species"] = sp_name
                    c["scientific_name"] = sci_name
                all_downloaded.extend(valid_cached)
                print(f"  [{sp_idx:2d}/{len(species_list)}] {sp_name:26s}: using {len(valid_cached)} cached open-license images")
                continue

        candidates = fetch_inat_candidates(sci_name, target_count=target_per_species + 6, max_pages=2)
        downloaded_sp: List[Dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=16) as pool:
            futures = [pool.submit(download_one, c, sp_raw_dir) for c in candidates[: target_per_species + 4]]
            for fut in as_completed(futures):
                res = fut.result()
                if res is not None:
                    res["species"] = sp_name
                    res["scientific_name"] = sci_name
                    downloaded_sp.append(res)
                if len(downloaded_sp) >= target_per_species:
                    break

        os.makedirs(sp_raw_dir, exist_ok=True)
        with open(meta_cache, "w", encoding="utf-8") as f:
            json.dump(downloaded_sp, f, indent=2)

        all_downloaded.extend(downloaded_sp)
        print(f"  [{sp_idx:2d}/{len(species_list)}] {sp_name:26s}: {len(downloaded_sp)} open-license images ready", flush=True)

    # -------------------------------------------------------------------------
    # Quality, Format, Corruption & Duplicate Audit
    # -------------------------------------------------------------------------
    print("\nRunning quality, corruption, SHA-256 & perceptual dHash duplicate audit...")
    detector = BirdDetector() if TORCH_AVAILABLE else None

    seen_sha: Set[str] = set()
    seen_dhashes: List[int] = []
    corrupt_count = 0
    low_res_count = 0
    exact_dup_count = 0
    near_dup_count = 0
    detector_cropped_count = 0
    widths: List[int] = []
    heights: List[int] = []

    clean_records: List[Dict[str, Any]] = []

    for rec in all_downloaded:
        fpath = rec["local_path"]
        try:
            with Image.open(fpath) as probe:
                probe.verify()
            with Image.open(fpath) as raw_im:
                img = ImageOps.exif_transpose(raw_im).convert("RGB")
                w, h = img.size
        except Exception:
            corrupt_count += 1
            continue

        if min(w, h) < 150:
            low_res_count += 1
            continue

        sha = compute_sha256(fpath)
        if sha in seen_sha:
            exact_dup_count += 1
            continue

        dh = compute_dhash(img)
        if any(hamming_distance(dh, prev_dh) <= 3 for prev_dh in seen_dhashes):
            near_dup_count += 1
            continue

        seen_sha.add(sha)
        seen_dhashes.append(dh)
        widths.append(w)
        heights.append(h)

        # Stage 1 bird localization crop
        cropped_img, was_cropped, det_score, det_box = crop_with_detector(img, detector)
        if was_cropped:
            detector_cropped_count += 1

        rec_clean = dict(rec)
        rec_clean.update({
            "sha256": sha,
            "dhash": str(dh),
            "width": w,
            "height": h,
            "detector_cropped": was_cropped,
            "detector_score": round(det_score, 4),
            "cropped_pil": cropped_img,
        })
        clean_records.append(rec_clean)

    # -------------------------------------------------------------------------
    # Leakage-Free Stratified Group Split (70% Train / 15% Val / 15% Test)
    # Grouped by observer (user_id) and observation_id per species
    # -------------------------------------------------------------------------
    if os.path.exists(split_root):
        shutil.rmtree(split_root)
    for split_name in ("train", "val", "test"):
        os.makedirs(os.path.join(split_root, split_name), exist_ok=True)

    rng = np.random.default_rng(seed)
    by_species: Dict[str, List[Dict[str, Any]]] = {}
    for rec in clean_records:
        by_species.setdefault(rec["species"], []).append(rec)

    split_counts = {"train": 0, "val": 0, "test": 0}
    per_species_counts: Dict[str, Dict[str, int]] = {}
    manifest_rows: List[Dict[str, Any]] = []

    for sp_name in sorted(by_species.keys()):
        items = list(by_species[sp_name])
        # Group by observer user_id so all photos from the same photographer stay in one split
        user_groups: Dict[int, List[Dict[str, Any]]] = {}
        for it in items:
            user_groups.setdefault(it["user_id"], []).append(it)

        group_keys = list(user_groups.keys())
        rng.shuffle(group_keys)

        n_total = len(items)
        n_val_target = max(1, int(round(0.15 * n_total)))
        n_test_target = max(1, int(round(0.15 * n_total)))

        val_items, test_items, train_items = [], [], []
        for gk in group_keys:
            grp = user_groups[gk]
            if len(val_items) < n_val_target:
                val_items.extend(grp)
            elif len(test_items) < n_test_target:
                test_items.extend(grp)
            else:
                train_items.extend(grp)

        per_species_counts[sp_name] = {
            "total": n_total,
            "train": len(train_items),
            "val": len(val_items),
            "test": len(test_items),
        }

        for split_name, subset in [("train", train_items), ("val", val_items), ("test", test_items)]:
            sp_split_dir = os.path.join(split_root, split_name, sp_name)
            os.makedirs(sp_split_dir, exist_ok=True)
            for it in subset:
                out_path = os.path.join(sp_split_dir, it["filename"])
                it["cropped_pil"].save(out_path, format="JPEG", quality=92)
                split_counts[split_name] += 1
                manifest_rows.append({
                    "species": sp_name,
                    "scientific_name": it["scientific_name"],
                    "split": split_name,
                    "filename": it["filename"],
                    "split_path": out_path,
                    "observation_id": it["observation_id"],
                    "user_id": it["user_id"],
                    "observer_login": it["observer_login"],
                    "license_code": it["license_code"],
                    "attribution": it["attribution"],
                    "sha256": it["sha256"],
                    "width": it["width"],
                    "height": it["height"],
                    "detector_cropped": it["detector_cropped"],
                    "detector_score": it["detector_score"],
                })

    # Write manifest CSV
    if manifest_rows:
        with open(manifest_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(manifest_rows[0].keys()))
            writer.writeheader()
            writer.writerows(manifest_rows)

    # Verify zero hash/observation leakage across splits
    split_hashes = {s: {r["sha256"] for r in manifest_rows if r["split"] == s} for s in ("train", "val", "test")}
    tv_overlap = len(split_hashes["train"] & split_hashes["val"])
    tt_overlap = len(split_hashes["train"] & split_hashes["test"])
    vt_overlap = len(split_hashes["val"] & split_hashes["test"])

    # Plot class distribution
    sp_names_sorted = sorted(per_species_counts.keys())
    totals = [per_species_counts[s]["total"] for s in sp_names_sorted]
    fig, ax = plt.subplots(figsize=(12, 8))
    y_pos = np.arange(len(sp_names_sorted))
    ax.barh(y_pos, totals, color="#2D6A4F")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(sp_names_sorted, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("Verified Open-License Images")
    ax.set_title("Indian Bird Dataset Distribution Across 33 Species (iNaturalist CC0/CC-BY/CC-BY-SA)")
    plt.tight_layout()
    plt.savefig(dist_plot_path, dpi=220)
    plt.close()

    # Write Dataset Analysis Report
    total_clean = len(clean_records)
    min_cls = min(totals) if totals else 0
    max_cls = max(totals) if totals else 0
    mean_cls = float(np.mean(totals)) if totals else 0.0
    missing_cls = [s for s in species_list if per_species_counts.get(s, {}).get("total", 0) == 0]

    table_lines = [
        "| Species | Scientific Name | Total | Train (70%) | Val (15%) | Test (15%) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for s in sp_names_sorted:
        c = per_species_counts[s]
        sci = INDIAN_BIRDS_DATABASE[s]["scientific_name"]
        table_lines.append(f"| {s} | *{sci}* | {c['total']} | {c['train']} | {c['val']} | {c['test']} |")

    report_md = f"""# Phase 2: Curated Indian Bird Dataset Analysis Report

**Source:** iNaturalist Research-Grade Open-Licensed Observations (`cc0`, `cc-by`, `cc-by-sa`)  
**Manifest File:** `{manifest_path}` (includes per-image `observation_id`, `user_id`, `license_code`, and `attribution`)  
**Distribution Chart:** `{dist_plot_path}`

---

## 1. Dataset Summary & Integrity Audit
- **Total Clean Images:** {total_clean}
- **Total Species:** {len(per_species_counts)} / {len(species_list)} supported Indian species
- **Missing Classes:** {len(missing_cls)} ({', '.join(missing_cls) if missing_cls else 'None'})
- **Images per Species:** min = {min_cls}, max = {max_cls}, mean = {mean_cls:.1f}
- **Corrupted / Unreadable Images Removed:** {corrupt_count}
- **Low-Resolution (<150px) Images Removed:** {low_res_count}
- **Exact SHA-256 Duplicates Removed:** {exact_dup_count}
- **Near-Duplicates (dHash Hamming <= 3) Removed:** {near_dup_count}
- **Stage 1 COCO Bird-Box Cropped Images:** {detector_cropped_count} ({(detector_cropped_count / max(1, total_clean)) * 100:.1f}%)
- **Image Dimensions Range:** {min(widths) if widths else 0}–{max(widths) if widths else 0} px (width) × {min(heights) if heights else 0}–{max(heights) if heights else 0} px (height)

## 2. Leakage-Free Group Split Summary
- **Train Split:** {split_counts['train']} images
- **Validation Split:** {split_counts['val']} images
- **Held-Out Test Split:** {split_counts['test']} images
- **Cross-Split SHA-256 Overlap:** Train∩Val = {tv_overlap}, Train∩Test = {tt_overlap}, Val∩Test = {vt_overlap}
- **Observer Grouping:** All photos from a given iNaturalist `user_id` and `observation_id` are assigned exclusively to a single split.

## 3. Per-Species Split Counts
{chr(10).join(table_lines)}
"""
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_md)

    print(f"\nDataset curation complete!")
    print(f"  Clean images: {total_clean} | Train={split_counts['train']} Val={split_counts['val']} Test={split_counts['test']}")
    print(f"  Cross-split overlaps: TV={tv_overlap}, TT={tt_overlap}, VT={vt_overlap}")
    print(f"  Report saved to: {report_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--per_species", type=int, default=45)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    curate_and_split(target_per_species=args.per_species, seed=args.seed)
