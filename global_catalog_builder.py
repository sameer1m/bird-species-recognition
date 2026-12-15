"""
Global Bird Taxonomy Catalog & BioCLIP Embedding Index Builder
=============================================================
1. Fetches verified global Aves species (taxon_id=3) from iNaturalist Taxa API
   (sorted by global observation count) and merges all 33 detailed Indian species
   from species_data.py.
2. Precomputes normalized BioCLIP (hf-hub:imageomics/bioclip) text embeddings
   for fast CPU inference across ~2,500 worldwide bird species.
3. Curates a small, independent open-license (CC0/CC-BY/CC-BY-SA) Global Bird
   Evaluation Set across 20 iconic non-Indian worldwide species for rigorous testing.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import json
import os
import time
from typing import Any, Dict, List
import urllib.parse
import urllib.request

import open_clip
from PIL import Image, ImageOps
import torch

from dataset_curator import ALLOWED_LICENSES, USER_AGENT, compute_sha256, crop_with_detector, download_one, fetch_inat_candidates
from model import BirdDetector
from species_data import INDIAN_BIRDS_DATABASE, get_complete_species_dossier


GLOBAL_EVAL_SPECIES = [
    ("Bald Eagle", "Haliaeetus leucocephalus"),
    ("Blue-and-gold Macaw", "Ara ararauna"),
    ("Common Kingfisher", "Alcedo atthis"),
    ("Snowy Owl", "Bubo scandiacus"),
    ("Atlantic Puffin", "Fratercula arctica"),
    ("Toco Toucan", "Ramphastos toco"),
    ("Emperor Penguin", "Aptenodytes forsteri"),
    ("Ruby-throated Hummingbird", "Archilochus colubris"),
    ("Mallard", "Anas platyrhynchos"),
    ("Great Blue Heron", "Ardea herodias"),
    ("European Robin", "Erithacus rubecula"),
    ("Mute Swan", "Cygnus olor"),
    ("Barn Owl", "Tyto alba"),
    ("Scarlet Macaw", "Ara macao"),
    ("Secretarybird", "Sagittarius serpentarius"),
    ("Superb Fairywren", "Malurus cyaneus"),
    ("Laughing Kookaburra", "Dacelo novaeguineae"),
    ("Kiwi", "Apteryx mantelli"),
    ("Resplendent Quetzal", "Pharomachrus mocinno"),
    ("American Flamingo", "Phoenicopterus ruber"),
]


def fetch_global_bird_catalog(target_species: int = 2500) -> List[Dict[str, Any]]:
    """Fetch top global bird species from iNaturalist Aves (taxon_id=3)."""
    catalog_by_sci: Dict[str, Dict[str, Any]] = {}

    # Seed first with all 33 curated Indian bird species
    for common, meta in sorted(INDIAN_BIRDS_DATABASE.items()):
        sci = meta["scientific_name"]
        dossier = get_complete_species_dossier(common)
        catalog_by_sci[sci.lower()] = {
            "common_name": common,
            "scientific_name": sci,
            "order": dossier.get("order", ""),
            "family": dossier.get("family", ""),
            "is_indian_curated": True,
            "category": meta.get("category", "Resident"),
            "status_in_india": meta.get("status_in_india", "Recorded in India"),
            "iucn_status": meta.get("iucn_status", "Least Concern (LC)"),
            "habitat": meta.get("habitat", ""),
            "diet": meta.get("diet", ""),
            "distribution": dossier.get("indian_distribution", ""),
            "reference_source": meta.get("reference_source", "Salim Ali (BNHS); eBird India"),
            "observations_count": 999999,
            "wikipedia_url": "",
        }

    per_page = 200
    max_pages = (target_species // per_page) + 2
    for page in range(1, max_pages + 1):
        if len(catalog_by_sci) >= target_species:
            break
        params = urllib.parse.urlencode({
            "taxon_id": 3,
            "rank": "species",
            "per_page": per_page,
            "page": page,
            "order_by": "observations_count",
        })
        url = f"https://api.inaturalist.org/v1/taxa?{params}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            print(f"  [WARN] Taxa page {page} failed: {exc}", flush=True)
            break

        results = data.get("results", [])
        if not results:
            break

        for t in results:
            sci = (t.get("name") or "").strip()
            if not sci or sci.lower() in catalog_by_sci:
                continue
            common = (t.get("preferred_common_name") or sci).strip()
            # Title-case common name cleanly
            common_clean = common[0].upper() + common[1:] if common else sci
            catalog_by_sci[sci.lower()] = {
                "common_name": common_clean,
                "scientific_name": sci,
                "order": "",
                "family": "",
                "is_indian_curated": False,
                "category": "Global Avian Taxon",
                "status_in_india": "Global Distribution",
                "iucn_status": "See IUCN Red List",
                "habitat": "Global avian taxon (refer to eBird / iNaturalist / BirdLife International for regional habitat).",
                "diet": "Species-specific avian diet (refer to global ornithological literature).",
                "distribution": "Global avian species cataloged via iNaturalist Aves taxonomy.",
                "reference_source": t.get("wikipedia_url") or "iNaturalist Aves Taxonomy / BirdLife International",
                "observations_count": int(t.get("observations_count") or 0),
                "wikipedia_url": t.get("wikipedia_url") or "",
            }
            if len(catalog_by_sci) >= target_species:
                break
        time.sleep(0.15)

    # Ensure all global evaluation species are present with exact common & scientific names
    for common_eval, sci_eval in GLOBAL_EVAL_SPECIES:
        if sci_eval.lower() in catalog_by_sci:
            catalog_by_sci[sci_eval.lower()]["common_name"] = common_eval
        else:
            catalog_by_sci[sci_eval.lower()] = {
                "common_name": common_eval,
                "scientific_name": sci_eval,
                "order": "",
                "family": "",
                "is_indian_curated": False,
                "category": "Global Avian Taxon",
                "status_in_india": "Global Distribution",
                "iucn_status": "See IUCN Red List",
                "habitat": "Global avian taxon (refer to eBird / iNaturalist / BirdLife International for regional habitat).",
                "diet": "Species-specific avian diet (refer to global ornithological literature).",
                "distribution": "Global avian species cataloged via iNaturalist Aves taxonomy.",
                "reference_source": "iNaturalist Aves Taxonomy / BirdLife International",
                "observations_count": 50000,
                "wikipedia_url": "",
            }

    catalog = sorted(
        catalog_by_sci.values(),
        key=lambda x: (not x["is_indian_curated"], -x["observations_count"], x["common_name"]),
    )
    return catalog


def build_bioclip_index(
    catalog: List[Dict[str, Any]],
    out_embed_path: str = os.path.join("models", "bioclip_global_index.pt"),
    batch_size: int = 128,
) -> None:
    """Encode all species taxonomic+common prompts with BioCLIP ViT-B/16."""
    print("Loading BioCLIP (hf-hub:imageomics/bioclip)...", flush=True)
    model, _, preprocess = open_clip.create_model_and_transforms("hf-hub:imageomics/bioclip")
    tokenizer = open_clip.get_tokenizer("hf-hub:imageomics/bioclip")
    model.eval()

    # Use dual-prompt ensembling per species (taxonomic + natural common name)
    prompts_a = [
        f"a photo of a {sp['common_name']} ({sp['scientific_name']}), a bird species."
        for sp in catalog
    ]
    prompts_b = [
        f"Animalia Chordata Aves {sp['scientific_name']} {sp['common_name']}"
        for sp in catalog
    ]

    all_feats = []
    with torch.no_grad():
        for i in range(0, len(catalog), batch_size):
            tok_a = tokenizer(prompts_a[i : i + batch_size])
            tok_b = tokenizer(prompts_b[i : i + batch_size])
            fa = model.encode_text(tok_a)
            fb = model.encode_text(tok_b)
            fa = fa / fa.norm(dim=-1, keepdim=True)
            fb = fb / fb.norm(dim=-1, keepdim=True)
            f_avg = (fa + fb) * 0.5
            f_avg = f_avg / f_avg.norm(dim=-1, keepdim=True)
            all_feats.append(f_avg.cpu().to(torch.float16))

    text_features = torch.cat(all_feats, dim=0)
    os.makedirs(os.path.dirname(os.path.abspath(out_embed_path)), exist_ok=True)
    torch.save(
        {
            "model_id": "hf-hub:imageomics/bioclip",
            "num_species": len(catalog),
            "logit_scale": float(model.logit_scale.exp().item()),
            "text_features": text_features,
        },
        out_embed_path,
    )
    print(f"Saved BioCLIP global index ({text_features.shape}) to {out_embed_path}", flush=True)


def curate_global_eval_set(
    out_dir: str = os.path.join("data", "global_birds_test"),
    manifest_path: str = os.path.join("data", "global_test_manifest.csv"),
    per_species: int = 4,
) -> None:
    """Download an open-license (CC0/CC-BY/CC-BY-SA) held-out test set for 20 global bird species."""
    os.makedirs(out_dir, exist_ok=True)
    detector = BirdDetector()
    rows = []

    print(f"\nCurating Global Evaluation Test Set ({len(GLOBAL_EVAL_SPECIES)} species x {per_species} images)...", flush=True)
    for common, sci in GLOBAL_EVAL_SPECIES:
        sp_dir = os.path.join(out_dir, common)
        candidates = fetch_inat_candidates(sci, target_count=per_species + 3, max_pages=1)
        downloaded = []
        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = [pool.submit(download_one, c, sp_dir) for c in candidates[: per_species + 2]]
            for fut in as_completed(futs):
                res = fut.result()
                if res is not None:
                    downloaded.append(res)
                if len(downloaded) >= per_species:
                    break

        for d in downloaded:
            try:
                with Image.open(d["local_path"]) as im:
                    pil_im = ImageOps.exif_transpose(im).convert("RGB")
                cropped, was_crop, det_sc, _ = crop_with_detector(pil_im, detector)
                cropped.save(d["local_path"], format="JPEG", quality=92)
                rows.append({
                    "species": common,
                    "scientific_name": sci,
                    "filename": d["filename"],
                    "local_path": d["local_path"],
                    "observation_id": d["observation_id"],
                    "user_id": d["user_id"],
                    "license_code": d["license_code"],
                    "attribution": d["attribution"],
                    "detector_cropped": was_crop,
                    "detector_score": round(det_sc, 4),
                })
            except Exception:
                pass
        print(f"  {common:28s} ({sci}): {len(downloaded)} open-license images", flush=True)

    if rows:
        with open(manifest_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    print(f"Global evaluation set ready: {len(rows)} images -> {manifest_path}", flush=True)


def main():
    catalog_path = os.path.join("data", "global_birds_catalog.json")
    catalog = fetch_global_bird_catalog(target_species=2500)
    os.makedirs("data", exist_ok=True)
    with open(catalog_path, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2)
    print(f"Saved {len(catalog)} global bird species to {catalog_path}", flush=True)

    build_bioclip_index(catalog)
    if not os.path.exists(os.path.join("data", "global_test_manifest.csv")):
        curate_global_eval_set(per_species=4)


if __name__ == "__main__":
    main()
