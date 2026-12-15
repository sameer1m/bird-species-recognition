"""
BIRD VISION AI — FastAPI Backend
================================
REST API powering:
- Two-stage Bird Detection + Calibrated Species Classification
- Indian Bird Species Knowledge Database (33 taxa + open-license photos)
- SQLite Analysis History & Real-Time Biodiversity Analytics
- PDF / CSV / HTML Report Generation
- Real Model Evaluation & Calibration Artifact Endpoints
"""

import base64
from collections import Counter
import csv
from datetime import datetime, timezone
import io
import json
import os
import re
from typing import Any, Dict, List, Optional
import urllib.parse
import urllib.request

import cv2
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
import numpy as np
from PIL import Image, ImageOps

from biodiversity import compute_biodiversity_dataframe
from history_store import (
    classify_confidence_status,
    clear_all_history,
    delete_analysis_record,
    get_all_history,
    get_dashboard_summary,
    get_verified_records,
    init_db,
    save_analysis_record,
    search_history,
)
from model import BirdClassifier
from report_generator import (
    REPORTLAB_AVAILABLE,
    generate_analysis_csv,
    generate_analysis_html,
    generate_analysis_pdf,
)
from single_report_pdf import generate_single_identification_pdf
from species_data import (
    get_all_supported_species,
    get_complete_species_dossier,
    get_species_metadata,
)


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THUMBNAILS_DIR = os.path.join(BASE_DIR, "data", "thumbnails")
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
CONTINENTS_ORDER = [
    "Asia",
    "Africa",
    "Europe",
    "North America",
    "South America",
    "Australia",
    "Antarctica",
]
MODEL_LIMITATIONS_TEXT = (
    "Hybrid engine combining Stage 1 COCO BirdDetector, fine-tuned EfficientNet-B2 (33 curated Indian species), "
    "and BioCLIP Global Zero-Shot recognition. Predictions on severely blurred, backlit, occluded, "
    "or rare unlisted taxa may abstain or show lower confidence."
)


app = FastAPI(
    title="BIRD VISION AI — Global Bird Identification & Biodiversity Platform",
    version="2.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


_CLASSIFIER: Optional[BirdClassifier] = None


def get_classifier() -> BirdClassifier:
    global _CLASSIFIER
    if _CLASSIFIER is None:
        _CLASSIFIER = BirdClassifier()
    return _CLASSIFIER


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    get_classifier()


def _species_slug(name: str) -> str:
    return name.lower().replace(" ", "_").replace("-", "_")


_GLOBAL_CATALOG_CACHE: Optional[List[Dict[str, Any]]] = None
_GLOBAL_CATALOG_MAP: Optional[Dict[str, Dict[str, Any]]] = None


def _get_global_catalog() -> List[Dict[str, Any]]:
    global _GLOBAL_CATALOG_CACHE, _GLOBAL_CATALOG_MAP
    if _GLOBAL_CATALOG_CACHE is None:
        cat_path = os.path.join(BASE_DIR, "data", "global_birds_catalog.json")
        if os.path.exists(cat_path):
            with open(cat_path, "r", encoding="utf-8") as f:
                _GLOBAL_CATALOG_CACHE = json.load(f)
        else:
            _GLOBAL_CATALOG_CACHE = []
        _GLOBAL_CATALOG_MAP = {
            item["common_name"].lower(): item for item in _GLOBAL_CATALOG_CACHE
        }
    return _GLOBAL_CATALOG_CACHE


def _find_species_image_and_attribution(species_name: str) -> Dict[str, Optional[str]]:
    """Find a verified open-license local photo & attribution from manifest, raw cache, or global eval cache."""
    manifest_path = os.path.join(BASE_DIR, "data", "dataset_manifest.csv")
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if row.get("species") == species_name:
                        sp_path = row.get("split_path", "")
                        if sp_path and not os.path.isabs(sp_path):
                            sp_path = os.path.join(BASE_DIR, sp_path)
                        if sp_path and os.path.exists(sp_path):
                            return {
                                "path": sp_path,
                                "attribution": f"{row.get('attribution', 'iNaturalist')} ({row.get('license_code', '').upper()})",
                            }
        except Exception:
            pass

    for folder_root in ("indian_birds_raw", "global_birds_test"):
        raw_dir = os.path.join(BASE_DIR, "data", folder_root, species_name)
        if os.path.isdir(raw_dir):
            meta_path = os.path.join(raw_dir, "_metadata.json")
            attr = "iNaturalist Research-Grade Open License"
            if os.path.exists(meta_path):
                try:
                    with open(meta_path, "r", encoding="utf-8") as f:
                        meta_items = json.load(f)
                    if meta_items:
                        attr = f"{meta_items[0].get('attribution', attr)} ({meta_items[0].get('license_code', '').upper()})"
                except Exception:
                    pass
            for fname in sorted(os.listdir(raw_dir)):
                if fname.lower().endswith((".jpg", ".jpeg", ".png")):
                    return {"path": os.path.join(raw_dir, fname), "attribution": attr}

    fallback_map = {
        "Indian Peafowl": "sample_indian_peafowl.jpg",
        "House Sparrow": "sample_house_sparrow.jpg",
        "Bar-headed Goose": "sample_bar_headed_goose.jpg",
        "Northern Shoveler": "test_shoveler.jpg",
        "Demoiselle Crane": "test_crane.jpg",
    }
    if species_name in fallback_map:
        cand = os.path.join(BASE_DIR, "sample_images", fallback_map[species_name])
        if os.path.exists(cand):
            return {"path": cand, "attribution": "Bundled verified sample photograph"}

    return {"path": None, "attribution": None}


_WIKI_RUNTIME_CACHE: Dict[str, Dict[str, str]] = {}


def _fetch_wiki_runtime_fallback(common_name: str, scientific_name: str, wiki_url: str = "") -> Dict[str, str]:
    """Fetch verified summary sentences from Wikipedia REST API on demand for unfeatured global taxa."""
    cache_key = (scientific_name or common_name).lower()
    if cache_key in _WIKI_RUNTIME_CACHE:
        return _WIKI_RUNTIME_CACHE[cache_key]

    titles: List[str] = []
    if wiki_url and "/wiki/" in wiki_url:
        slug = wiki_url.split("/wiki/")[-1].strip()
        if slug:
            titles.append(urllib.parse.unquote(slug))
    if common_name:
        titles.append(common_name.replace(" ", "_"))
    if scientific_name:
        titles.append(scientific_name.replace(" ", "_"))

    out = {"description": "", "interesting_facts": ""}
    for t in titles:
        try:
            enc = urllib.parse.quote(t, safe="()")
            req = urllib.request.Request(
                f"https://en.wikipedia.org/api/rest_v1/page/summary/{enc}",
                headers={"User-Agent": "BirdVisionAI/2.2 (Educational Review Project)"},
            )
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if data.get("type") == "standard" and data.get("extract"):
                extract = " ".join(str(data["extract"]).split())
                sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", extract) if len(s.strip()) > 20]
                out["description"] = " ".join(sentences[:2]) if sentences else extract[:320]
                out["interesting_facts"] = " ".join(sentences[2:4]) if len(sentences) > 2 else ""
                break
        except Exception:
            continue
    _WIKI_RUNTIME_CACHE[cache_key] = out
    return out


def _save_analysis_thumbnail(analysis_id: str, pil_img: Image.Image) -> Optional[str]:
    """Save a compact JPEG copy of the uploaded photo for per-identification PDF reports."""
    try:
        os.makedirs(THUMBNAILS_DIR, exist_ok=True)
        out_path = os.path.join(THUMBNAILS_DIR, f"{analysis_id}.jpg")
        thumb = pil_img.convert("RGB")
        thumb.thumbnail((720, 720))
        thumb.save(out_path, format="JPEG", quality=88)
        return out_path
    except Exception:
        return None


def _build_species_info(
    species_name: str,
    ref_override: Optional[Dict[str, Any]] = None,
    allow_wiki_lookup: bool = False,
) -> Dict[str, Any]:
    _get_global_catalog()
    cat_item = (_GLOBAL_CATALOG_MAP or {}).get(species_name.lower(), {})
    meta = get_species_metadata(species_name)
    img_meta = _find_species_image_and_attribution(species_name)
    slug = _species_slug(species_name)

    if meta is not None:
        dossier = get_complete_species_dossier(species_name)
        continents = cat_item.get("continents") or ["Asia"]
        facts = cat_item.get("interesting_facts") or f"{dossier.get('ecological_role', '')} {dossier.get('migration_details', '')}".strip()
        return {
            "common_name": species_name,
            "scientific_name": dossier.get("scientific_name", ""),
            "order": dossier.get("order") or cat_item.get("order") or "Aves",
            "family": dossier.get("family") or cat_item.get("family") or "",
            "category": meta.get("category", "Resident"),
            "status_in_india": meta.get("status_in_india", "Resident"),
            "iucn_status": dossier.get("iucn_status", "Least Concern (LC)"),
            "conservation_status": cat_item.get("conservation_status") or dossier.get("iucn_status", "Least Concern (LC)"),
            "continents": continents,
            "region": dossier.get("indian_distribution", ""),
            "habitat": dossier.get("habitat", ""),
            "diet": dossier.get("diet", ""),
            "distribution": dossier.get("indian_distribution", ""),
            "behaviour": f"{dossier.get('ecological_role', '')} {dossier.get('breeding_biology', '')}".strip(),
            "description": cat_item.get("description") or dossier.get("plumage_identification", ""),
            "interesting_facts": facts,
            "migration_details": dossier.get("migration_details", ""),
            "reference_source": dossier.get("reference_source", ""),
            "image_url": f"/api/species/{slug}/image" if img_meta["path"] else None,
            "image_attribution": img_meta["attribution"],
            "is_featured": True,
        }

    ref = ref_override or cat_item
    desc = cat_item.get("description") or ""
    facts = cat_item.get("interesting_facts") or ""
    if allow_wiki_lookup and not desc:
        wiki = _fetch_wiki_runtime_fallback(
            cat_item.get("common_name", species_name),
            ref.get("scientific_name", ""),
            cat_item.get("wikipedia_url", ""),
        )
        desc = wiki["description"]
        facts = wiki["interesting_facts"]

    continents = cat_item.get("continents") or ref.get("continents") or []
    region = cat_item.get("region") or ref.get("distribution", "Global avian distribution")
    iucn = cat_item.get("conservation_status") or ref.get("iucn_status", "See IUCN Red List")
    return {
        "common_name": cat_item.get("common_name", species_name),
        "scientific_name": ref.get("scientific_name", ""),
        "order": cat_item.get("order") or ref.get("order") or "Aves",
        "family": cat_item.get("family") or ref.get("family") or "",
        "category": ref.get("category", "Global Avian Taxon"),
        "status_in_india": ref.get("status_in_india", "Global Distribution"),
        "iucn_status": iucn,
        "conservation_status": iucn,
        "continents": continents,
        "region": region,
        "habitat": cat_item.get("habitat") or ref.get("habitat", "Global avian habitat."),
        "diet": cat_item.get("diet") or ref.get("diet", "Species-specific avian diet."),
        "distribution": cat_item.get("distribution") or region,
        "behaviour": desc or "Identified via BioCLIP global taxonomic vision-language embedding.",
        "description": desc,
        "interesting_facts": facts,
        "migration_details": region,
        "reference_source": cat_item.get("reference_source") or ref.get("reference_source", "iNaturalist Aves Taxonomy"),
        "image_url": f"/api/species/{slug}/image" if img_meta["path"] else None,
        "image_attribution": img_meta["attribution"],
        "is_featured": bool(cat_item.get("is_featured")),
    }


def _annotate_image_cv2(pil_img: Image.Image, detected_birds: List[Dict[str, Any]]) -> Optional[str]:
    """Draw bounding boxes on an image using OpenCV and return base64 JPEG data URL."""
    boxes = [b for b in (detected_birds or []) if isinstance(b.get("box"), (list, tuple)) and len(b["box"]) == 4]
    if not boxes:
        return None

    rgb = np.array(pil_img.convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    h, w = bgr.shape[:2]
    thickness = max(2, int(round(min(h, w) * 0.004)))

    for idx, b in enumerate(boxes, start=1):
        x1, y1, x2, y2 = [int(round(float(c))) for c in b["box"]]
        is_unc = bool(b.get("is_uncertain", False))
        color = (24, 150, 217) if is_unc else (88, 183, 52)  # BGR: amber vs sage-emerald
        cv2.rectangle(bgr, (x1, y1), (x2, y2), color, thickness)

        label = "Uncertain" if is_unc else b.get("top_species", f"Bird #{idx}")
        det_pct = b.get("detection_percent", "")
        tag = f"#{idx} {label} ({det_pct})" if det_pct else f"#{idx} {label}"
        font_scale = max(0.45, min(0.75, min(h, w) / 900.0))
        (tw, th), baseline = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 1)
        ty1 = max(0, y1 - th - 10)
        cv2.rectangle(bgr, (x1, ty1), (min(w, x1 + tw + 10), ty1 + th + 10), color, -1)
        cv2.putText(bgr, tag, (x1 + 5, ty1 + th + 4), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), 1, cv2.LINE_AA)

    ok, encoded = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    if not ok:
        return None
    b64 = base64.b64encode(encoded.tobytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    clf = get_classifier()
    global_cat = _get_global_catalog()
    bio_available = bool(clf.global_classifier and clf.global_classifier.available)
    return {
        "status": "ok",
        "app_name": "BIRD VISION AI",
        "model_name": f"{clf.model_name} + BioCLIP" if bio_available else clf.model_name,
        "is_fine_tuned": clf.is_fine_tuned,
        "is_hf_fallback": clf.is_hf_model,
        "bioclip_available": bio_available,
        "num_classes": len(global_cat) if bio_available else clf.num_classes,
        "img_size": clf.img_size,
        "temperature": clf.temperature,
        "recommended_threshold": clf.recommended_threshold,
        "device": str(clf.device),
        "weights_status": clf.weights_status_message,
        "supported_indian_species_count": len(get_all_supported_species()),
        "supported_global_species_count": len(global_cat) if global_cat else len(get_all_supported_species()),
    }


@app.post("/api/identify")
async def identify_birds(
    files: List[UploadFile] = File(...),
    confidence_threshold: Optional[float] = Form(default=None),
) -> Dict[str, Any]:
    clf = get_classifier()
    threshold = float(confidence_threshold) if confidence_threshold is not None else float(clf.recommended_threshold)
    threshold = max(0.10, min(0.95, threshold))

    results: List[Dict[str, Any]] = []
    for uf in files:
        fname = uf.filename or "uploaded_image"
        ext = os.path.splitext(fname.lower())[1]
        if ext not in ALLOWED_EXTENSIONS:
            results.append({
                "filename": fname,
                "dimensions": "Unsupported",
                "file_size_bytes": 0,
                "detection_status": "INVALID_FORMAT",
                "bird_detected": False,
                "is_uncertain": True,
                "predicted_species": "Unsupported Format",
                "scientific_name": "",
                "confidence": 0.0,
                "confidence_percent": "0.0%",
                "confidence_status": "Rejected (Unsupported Format)",
                "status_message": "Unsupported file format. Please upload a JPG, JPEG, or PNG image.",
                "normalized_entropy": 1.0,
                "top_3_predictions": [],
                "detected_birds": [],
                "detected_non_birds": [],
                "species_info": None,
                "annotated_image_b64": None,
                "model_limitations": MODEL_LIMITATIONS_TEXT,
                "error": f"Unsupported file extension: {ext}",
            })
            continue

        raw_bytes = await uf.read()
        if len(raw_bytes) == 0 or len(raw_bytes) > MAX_UPLOAD_BYTES:
            results.append({
                "filename": fname,
                "dimensions": "Invalid Size",
                "file_size_bytes": len(raw_bytes),
                "detection_status": "INVALID_SIZE",
                "bird_detected": False,
                "is_uncertain": True,
                "predicted_species": "Invalid File Size",
                "scientific_name": "",
                "confidence": 0.0,
                "confidence_percent": "0.0%",
                "confidence_status": "Rejected (Invalid Size)",
                "status_message": "File is empty or exceeds the 15 MB limit.",
                "normalized_entropy": 1.0,
                "top_3_predictions": [],
                "detected_birds": [],
                "detected_non_birds": [],
                "species_info": None,
                "annotated_image_b64": None,
                "model_limitations": MODEL_LIMITATIONS_TEXT,
                "error": "File is empty or exceeds 15 MB.",
            })
            continue

        try:
            with Image.open(io.BytesIO(raw_bytes)) as probe:
                probe.verify()
            with Image.open(io.BytesIO(raw_bytes)) as raw_im:
                pil_img = ImageOps.exif_transpose(raw_im).convert("RGB")
                dimensions = f"{pil_img.width} x {pil_img.height} px"
        except Exception as exc:
            results.append({
                "filename": fname,
                "dimensions": "Corrupted",
                "file_size_bytes": len(raw_bytes),
                "detection_status": "CORRUPTED",
                "bird_detected": False,
                "is_uncertain": True,
                "predicted_species": "Corrupted Image",
                "scientific_name": "",
                "confidence": 0.0,
                "confidence_percent": "0.0%",
                "confidence_status": "Rejected (Corrupted Image)",
                "status_message": "Unable to decode this file as a valid image.",
                "normalized_entropy": 1.0,
                "top_3_predictions": [],
                "detected_birds": [],
                "detected_non_birds": [],
                "species_info": None,
                "annotated_image_b64": None,
                "model_limitations": MODEL_LIMITATIONS_TEXT,
                "error": f"Image decoding failed: {exc}",
            })
            continue

        pred = clf.predict(pil_img, confidence_threshold=threshold, top_k=5)
        det_status = pred.get("detection_status", "ERROR")
        bird_detected = bool(pred.get("bird_detected", False))
        is_uncertain = bool(pred.get("is_uncertain", True))
        top_conf = float(pred.get("top_confidence", 0.0))
        conf_pct = pred.get("confidence_percent", f"{top_conf * 100:.1f}%")
        detected_birds = pred.get("detected_birds", [])
        detected_non_birds = pred.get("detected_non_birds", [])
        status_msg = pred.get("status_message", "")

        species_info = None
        short_desc = ""
        if bird_detected and not is_uncertain:
            pred_species = pred.get("top_species", "Verified Bird")
            species_info = _build_species_info(pred_species, ref_override=pred.get("reference_data"), allow_wiki_lookup=True)
            sci_name = species_info["scientific_name"]
            short_desc = species_info.get("description") or f"{species_info['status_in_india']}. Habitat: {species_info['habitat']}"
        elif det_status == "NO_BIRD":
            pred_species = "No Bird Detected"
            sci_name = ""
        elif det_status == "UNCERTAIN_BIRD":
            pred_species = "Uncertain Bird Detection"
            sci_name = ""
        else:
            pred_species = "Unable to Confidently Identify"
            sci_name = ""

        conf_status = classify_confidence_status(bird_detected, det_status, is_uncertain, top_conf)
        top_3 = (pred.get("top_predictions") or [])[:3] if bird_detected else []
        boxes = [b.get("box") for b in detected_birds if b.get("box")]

        analysis_id = save_analysis_record({
            "filename": fname,
            "image_dimensions": dimensions,
            "file_size_bytes": len(raw_bytes),
            "predicted_species": pred_species,
            "scientific_name": sci_name,
            "confidence": top_conf,
            "confidence_percent": conf_pct,
            "confidence_status": conf_status,
            "detection_status": det_status,
            "bird_detected": bird_detected,
            "is_uncertain": is_uncertain,
            "bird_count": len(detected_birds),
            "status_message": status_msg,
            "species_description": short_desc,
            "bounding_boxes": boxes,
            "top_predictions": top_3 if (bird_detected and not is_uncertain) else [],
        })
        _save_analysis_thumbnail(analysis_id, pil_img)

        annotated_b64 = _annotate_image_cv2(pil_img, detected_birds) if bird_detected else None

        results.append({
            "analysis_id": analysis_id,
            "filename": fname,
            "dimensions": dimensions,
            "file_size_bytes": len(raw_bytes),
            "detection_status": det_status,
            "bird_detected": bird_detected,
            "is_uncertain": is_uncertain,
            "predicted_species": pred_species,
            "scientific_name": sci_name,
            "confidence": top_conf,
            "confidence_percent": conf_pct,
            "confidence_status": conf_status,
            "status_message": status_msg,
            "normalized_entropy": float(pred.get("normalized_entropy", 1.0)),
            "top_3_predictions": top_3,
            "detected_birds": [
                {
                    "bird_index": b.get("bird_index", 1),
                    "box": b.get("box", []),
                    "detection_score": float(b.get("detection_score", 0.0)),
                    "detection_percent": b.get("detection_percent", "0%"),
                    "top_species": "Uncertain" if b.get("is_uncertain") else b.get("top_species", ""),
                    "confidence": float(b.get("top_confidence", 0.0)),
                    "confidence_percent": b.get("confidence_percent", "0.0%"),
                    "is_uncertain": bool(b.get("is_uncertain", True)),
                }
                for b in detected_birds
            ],
            "detected_non_birds": detected_non_birds,
            "species_info": species_info,
            "annotated_image_b64": annotated_b64,
            "model_limitations": MODEL_LIMITATIONS_TEXT,
            "error": None,
        })

    return {"threshold_used": threshold, "count": len(results), "results": results}


SEARCH_SYNONYMS: Dict[str, List[str]] = {
    "peacock": ["peafowl", "pavo"],
    "peahen": ["peafowl", "pavo"],
    "parrot": ["parakeet", "macaw", "cockatoo", "lorikeet", "conure", "amazon", "lovebird", "psittaculidae", "psittacidae"],
    "pigeon": ["dove", "columbidae", "pigeon"],
    "seagull": ["gull", "laridae"],
    "mynah": ["myna"],
    "kingfisher": ["kingfisher", "kookaburra", "alcedinidae"],
    "hawk": ["shikra", "kite", "harrier", "sparrowhawk", "accipitridae"],
}


def _normalize_search_text(txt: str) -> str:
    return re.sub(r"[\s\-_]+", " ", (txt or "").lower()).strip()


def _matches_bird_query(q_low: str, hay_raw: str) -> bool:
    q_norm = _normalize_search_text(q_low)
    hay_norm = _normalize_search_text(hay_raw)
    if q_norm in hay_norm:
        return True
    tokens = q_norm.split()
    for tok in tokens:
        syns = SEARCH_SYNONYMS.get(tok, [])
        if any(s in hay_norm for s in syns):
            return True
    return False


@app.get("/api/species")
def list_species(
    q: str = Query(default=""),
    category: str = Query(default="All"),
    iucn: str = Query(default="All"),
    scope: str = Query(default="All"),
    continent: str = Query(default="All"),
    featured_only: bool = Query(default=False),
    limit: int = Query(default=80, ge=1, le=500),
) -> Dict[str, Any]:
    global_cat = _get_global_catalog()
    source_entries = sorted(
        global_cat,
        key=lambda x: (not bool(x.get("is_featured")), not bool(x.get("is_indian_curated")), -int(x.get("observations_count", 0))),
    ) if global_cat else [{"common_name": n} for n in get_all_supported_species()]
    source_names = [item["common_name"] for item in source_entries]

    q_low = q.strip().lower()
    iucn_low = iucn.strip().lower()
    items = []
    matched_total = 0

    for item_name in source_names:
        cat_entry = (_GLOBAL_CATALOG_MAP or {}).get(item_name.lower(), {})
        is_ind = bool(cat_entry.get("is_indian_curated", get_species_metadata(item_name) is not None))
        is_feat = bool(cat_entry.get("is_featured", is_ind))
        if featured_only and not is_feat:
            continue
        if scope == "Indian Curated" and not is_ind:
            continue
        if scope == "Global Taxa" and is_ind:
            continue

        entry_continents = cat_entry.get("continents") or (["Asia"] if is_ind else [])
        if continent != "All" and continent not in entry_continents:
            continue

        if category != "All":
            item_cat = (get_species_metadata(item_name) or cat_entry).get("category", "Global Avian Taxon")
            if item_cat != category:
                continue
        if q_low:
            hay_fast = " ".join([
                item_name,
                cat_entry.get("scientific_name", ""),
                cat_entry.get("order", ""),
                cat_entry.get("family", ""),
                cat_entry.get("habitat", ""),
                cat_entry.get("distribution", ""),
                cat_entry.get("description", ""),
                cat_entry.get("interesting_facts", ""),
                " ".join(entry_continents),
            ])
            if not _matches_bird_query(q_low, hay_fast) and not is_ind:
                continue

        info = _build_species_info(item_name)
        if iucn != "All" and iucn_low not in info["iucn_status"].lower():
            continue
        if q_low:
            hay = " ".join([
                info["common_name"],
                info["scientific_name"],
                info.get("order", ""),
                info.get("family", ""),
                info["habitat"],
                info["distribution"],
                info["behaviour"],
                info.get("description", ""),
                info.get("interesting_facts", ""),
                " ".join(info.get("continents") or []),
            ])
            if not _matches_bird_query(q_low, hay):
                continue
        matched_total += 1
        if len(items) < limit:
            items.append(info)

    return {"total": len(source_names), "matched_total": matched_total, "count": len(items), "species": items}


@app.get("/api/species/{slug}/image")
def get_species_image(slug: str):
    global_cat = _get_global_catalog()
    candidates = [item["common_name"] for item in global_cat] if global_cat else get_all_supported_species()
    for name in candidates:
        if _species_slug(name) == slug:
            img_meta = _find_species_image_and_attribution(name)
            if img_meta["path"] and os.path.exists(img_meta["path"]):
                return FileResponse(img_meta["path"])
    raise HTTPException(status_code=404, detail="Species reference image not found.")


@app.get("/api/dashboard")
def dashboard_metrics() -> Dict[str, Any]:
    records = get_all_history()
    summary = get_dashboard_summary(records)
    verified = get_verified_records(records)
    bio_df, bio_metrics = compute_biodiversity_dataframe(verified)
    global_cat = _get_global_catalog()

    # Continent distribution across enriched showcase catalog
    continent_counts: Dict[str, int] = {c: 0 for c in CONTINENTS_ORDER}
    featured_with_photos: List[Dict[str, Any]] = []
    for item in global_cat:
        for cont in (item.get("continents") or []):
            if cont in continent_counts:
                continent_counts[cont] += 1
        if item.get("is_featured"):
            img_meta = _find_species_image_and_attribution(item["common_name"])
            if img_meta["path"]:
                featured_with_photos.append(item)

    bird_of_the_day = None
    if featured_with_photos:
        day_idx = datetime.now(timezone.utc).timetuple().tm_yday % len(featured_with_photos)
        bird_of_the_day = _build_species_info(featured_with_photos[day_idx]["common_name"])

    did_you_know = [
        {
            "fact": "Amur Falcons perform one of the longest regular avian overwater migrations, traveling from northeastern Asia via Nagaland (India) across the Arabian Sea to southern Africa.",
            "species": "Amur Falcon",
        },
        {
            "fact": "Emperor Penguins can dive beyond 500 meters and hold their breath for over 20 minutes while foraging beneath Antarctic pack ice.",
            "species": "Emperor Penguin",
        },
        {
            "fact": "The Sarus Crane stands up to 1.8 meters tall, making it the tallest flying bird on Earth.",
            "species": "Sarus Crane",
        },
        {
            "fact": "Barn Owls hunt in near-total darkness using asymmetrically positioned ear openings that triangulate sound elevation and azimuth simultaneously.",
            "species": "Barn Owl",
        },
        {
            "fact": "Brown Kiwis have external nostrils positioned near the very tip of their long bills, allowing them to sniff out earthworms deep in forest soil.",
            "species": "Kiwi",
        },
    ]

    return {
        "summary": summary,
        "biodiversity": bio_metrics,
        "species_distribution": bio_df.to_dict(orient="records") if not bio_df.empty else [],
        "recent_history": records[:10],
        "supported_global_species_count": len(global_cat) if global_cat else len(get_all_supported_species()),
        "supported_indian_species_count": len(get_all_supported_species()),
        "bird_of_the_day": bird_of_the_day,
        "did_you_know": did_you_know,
        "continent_counts": [{"continent": c, "featured_species": continent_counts[c]} for c in CONTINENTS_ORDER],
    }


@app.get("/api/biodiversity")
def biodiversity_analytics() -> Dict[str, Any]:
    records = get_all_history()
    verified = get_verified_records(records)
    bio_df, bio_metrics = compute_biodiversity_dataframe(verified)

    # Habitat distribution derived strictly from verified identified species metadata
    habitat_counts: Counter = Counter()
    monthly_counts: Counter = Counter()
    for r in verified:
        sp_label = r.get("predicted_species", "")
        meta = get_species_metadata(sp_label)
        if meta and meta.get("habitat"):
            primary_hab = meta["habitat"].split(",")[0].strip()
        else:
            info = _build_species_info(sp_label)
            primary_hab = (info.get("habitat") or "General Avian Habitat").split(",")[0].split(".")[0].strip()
        habitat_counts[primary_hab[:48]] += 1
        dt_str = r.get("analyzed_at", "")
        if len(dt_str) >= 7:
            monthly_counts[dt_str[:7]] += 1

    return {
        "total_images_analysed": len(records),
        "verified_identifications": len(verified),
        "unique_species_identified": bio_metrics["species_richness"],
        "shannon_diversity_index": bio_metrics["shannon_index"],
        "pielou_evenness": bio_metrics["evenness"],
        "simpson_dominance": bio_metrics["simpson_dominance"],
        "simpson_diversity_index": bio_metrics["simpson_diversity"],
        "inverse_simpson": bio_metrics["inverse_simpson"],
        "species_frequency": bio_df.to_dict(orient="records") if not bio_df.empty else [],
        "habitat_distribution": [{"habitat": k, "count": v} for k, v in habitat_counts.most_common()],
        "monthly_activity": [{"month": k, "count": v} for k, v in sorted(monthly_counts.items())],
        "disclaimer": (
            "Biodiversity metrics reflect only the uploaded and analyzed image dataset. "
            "Image identification counts do not represent the true ecological population of a forest or region."
        ),
    }


@app.get("/api/history")
def list_history(
    q: str = Query(default=""),
    species: str = Query(default="All"),
    status: str = Query(default="All"),
) -> Dict[str, Any]:
    records = search_history(query=q, species_filter=species, status_filter=status)
    all_records = get_all_history()
    return {
        "total": len(all_records),
        "count": len(records),
        "available_species": sorted({r["predicted_species"] for r in all_records}),
        "available_statuses": sorted({r["detection_status"] for r in all_records}),
        "records": records,
    }


@app.delete("/api/history/{analysis_id}")
def delete_one_history(analysis_id: str) -> Dict[str, Any]:
    deleted = delete_analysis_record(analysis_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Analysis ID not found.")
    thumb_path = os.path.join(THUMBNAILS_DIR, f"{analysis_id}.jpg")
    if os.path.exists(thumb_path):
        try:
            os.remove(thumb_path)
        except OSError:
            pass
    return {"deleted": True, "analysis_id": analysis_id}


@app.delete("/api/history")
def delete_all_history(confirm: bool = Query(default=False)) -> Dict[str, Any]:
    if not confirm:
        raise HTTPException(status_code=400, detail="Confirmation parameter confirm=true is required.")
    count = clear_all_history()
    if os.path.isdir(THUMBNAILS_DIR):
        for fname in os.listdir(THUMBNAILS_DIR):
            if fname.lower().endswith((".jpg", ".jpeg", ".png")):
                try:
                    os.remove(os.path.join(THUMBNAILS_DIR, fname))
                except OSError:
                    pass
    return {"cleared": True, "deleted_count": count}


@app.get("/api/history/{analysis_id}/pdf")
def download_single_identification_pdf(analysis_id: str) -> Response:
    if not REPORTLAB_AVAILABLE:
        raise HTTPException(status_code=500, detail="ReportLab is not installed.")
    records = get_all_history()
    rec = next((r for r in records if r.get("analysis_id") == analysis_id), None)
    if rec is None:
        raise HTTPException(status_code=404, detail="Analysis ID not found.")

    sp_name = str(rec.get("predicted_species") or "")
    species_info = (
        _build_species_info(sp_name, allow_wiki_lookup=True)
        if rec.get("bird_detected") and not rec.get("is_uncertain")
        else {
            "common_name": sp_name,
            "scientific_name": rec.get("scientific_name") or "Not assigned",
            "order": "Aves",
            "family": "Abstained / Uncertain",
            "region": "Not assigned due to uncertain or non-avian input.",
            "habitat": "N/A",
            "diet": "N/A",
            "description": rec.get("status_message") or "System abstained to prevent fabricated species predictions.",
            "interesting_facts": "Upload a sharp, clear bird photograph to generate full species facts.",
            "conservation_status": "Not evaluated",
            "reference_source": "BIRD VISION AI Abstention Policy",
        }
    )
    thumb_path = os.path.join(THUMBNAILS_DIR, f"{analysis_id}.jpg")
    pdf_bytes = generate_single_identification_pdf(
        record=rec,
        species_info=species_info,
        image_path=thumb_path if os.path.exists(thumb_path) else None,
        top_predictions=rec.get("top_predictions") or [],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="bird_vision_ai_report_{analysis_id}.pdf"'},
    )


@app.get("/api/reports/csv")
def download_csv_report() -> Response:
    records = get_all_history()
    csv_txt = generate_analysis_csv(records)
    return Response(
        content=csv_txt,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="wingwatch_ai_results.csv"'},
    )


@app.get("/api/reports/html")
def download_html_report() -> HTMLResponse:
    records = get_all_history()
    html_txt = generate_analysis_html(records)
    return HTMLResponse(
        content=html_txt,
        headers={"Content-Disposition": 'attachment; filename="wingwatch_ai_report.html"'},
    )


@app.get("/api/reports/pdf")
def download_pdf_report() -> Response:
    if not REPORTLAB_AVAILABLE:
        raise HTTPException(status_code=500, detail="ReportLab is not installed.")
    records = get_all_history()
    pdf_bytes = generate_analysis_pdf(records)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="wingwatch_ai_report.pdf"'},
    )


@app.get("/api/evaluation")
def get_evaluation_artifacts() -> Dict[str, Any]:
    """Serve actual experimental training, benchmark, and evaluation results."""
    best_meta = None
    best_path = os.path.join(BASE_DIR, "models", "best_model_meta.json")
    if os.path.exists(best_path):
        with open(best_path, "r", encoding="utf-8") as f:
            best_meta = json.load(f)

    eval_reports: Dict[str, Any] = {}
    rep_dir = os.path.join(BASE_DIR, "reports")
    if os.path.isdir(rep_dir):
        for fname in sorted(os.listdir(rep_dir)):
            if fname.startswith("eval_") and fname.endswith(".json"):
                with open(os.path.join(rep_dir, fname), "r", encoding="utf-8") as f:
                    eval_reports[fname] = json.load(f)

    dataset_summary_md = ""
    ds_rep = os.path.join(rep_dir, "DATASET_ANALYSIS_REPORT.md")
    if os.path.exists(ds_rep):
        with open(ds_rep, "r", encoding="utf-8") as f:
            dataset_summary_md = f.read()

    global_eval = None
    global_eval_path = os.path.join(rep_dir, "eval_global_bioclip.json")
    if os.path.exists(global_eval_path):
        with open(global_eval_path, "r", encoding="utf-8") as f:
            global_eval = json.load(f)

    return {
        "best_model": best_meta,
        "evaluations": eval_reports,
        "global_evaluation": global_eval,
        "dataset_report_md": dataset_summary_md,
        "available_plots": [
            fname for fname in sorted(os.listdir(rep_dir))
            if fname.endswith(".png") and fname != "bmsitm_header.png"
        ] if os.path.isdir(rep_dir) else [],
    }


@app.get("/api/artifacts/{filename}")
def get_report_artifact(filename: str):
    safe_name = os.path.basename(filename)
    path = os.path.join(BASE_DIR, "reports", safe_name)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Artifact not found.")
    return FileResponse(path)


_FRONTEND_DIST = os.path.join(BASE_DIR, "frontend", "dist")
if os.path.isdir(_FRONTEND_DIST):
    app.mount("/", StaticFiles(directory=_FRONTEND_DIST, html=True), name="frontend")
