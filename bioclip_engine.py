"""
BioCLIP Global Avian Recognition Engine
=======================================
Zero-shot fine-grained recognition across 2,500+ global bird species using
Imageomics BioCLIP (hf-hub:imageomics/bioclip) and precomputed taxonomic+common
name text embeddings, with scalar temperature calibration.
"""

import json
import math
import os
from typing import Any, Dict, List, Optional

import open_clip
from PIL import Image
import torch

from species_data import get_species_metadata


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CATALOG_PATH = os.path.join(BASE_DIR, "data", "global_birds_catalog.json")
DEFAULT_INDEX_PATH = os.path.join(BASE_DIR, "models", "bioclip_global_index.pt")


class BioCLIPGlobalClassifier:
    """Global bird species recognizer powered by Imageomics BioCLIP."""

    def __init__(
        self,
        catalog_path: str = DEFAULT_CATALOG_PATH,
        index_path: str = DEFAULT_INDEX_PATH,
        temperature: float = 1.0,
        device: Optional[str] = None,
    ):
        self.available = False
        self.catalog: List[Dict[str, Any]] = []
        self.text_features: Optional[torch.Tensor] = None
        self.logit_scale: float = 100.0
        self.temperature: float = float(temperature)
        self.model = None
        self.preprocess = None
        self.device = torch.device(device) if device else torch.device("cuda" if torch.cuda.is_available() else "cpu")

        if not (os.path.exists(catalog_path) and os.path.exists(index_path)):
            return

        try:
            with open(catalog_path, "r", encoding="utf-8") as f:
                self.catalog = json.load(f)

            idx_blob = torch.load(index_path, map_location=self.device, weights_only=False)
            self.text_features = idx_blob["text_features"].to(self.device).float()
            self.logit_scale = float(idx_blob.get("logit_scale", 100.0))
            if "temperature" in idx_blob:
                self.temperature = float(idx_blob["temperature"])

            self.model, _, self.preprocess = open_clip.create_model_and_transforms("hf-hub:imageomics/bioclip")
            self.model.to(self.device)
            self.model.eval()
            self.available = len(self.catalog) == self.text_features.shape[0]
        except Exception as exc:
            print(f"Warning: Could not initialize BioCLIPGlobalClassifier: {exc}")
            self.available = False

    def compute_logits(self, image: Image.Image) -> torch.Tensor:
        """Compute raw BioCLIP similarity logits across all cataloged global bird species."""
        if not self.available or self.model is None or self.text_features is None:
            raise RuntimeError("BioCLIPGlobalClassifier is not available.")

        if image.mode != "RGB":
            image = image.convert("RGB")
        img_tensor = self.preprocess(image).unsqueeze(0).to(self.device)
        with torch.no_grad():
            img_feat = self.model.encode_image(img_tensor)
            img_feat = img_feat / img_feat.norm(dim=-1, keepdim=True)
            logits = self.logit_scale * (img_feat @ self.text_features.T)
        return logits.squeeze(0)

    def predict_region(
        self,
        image: Image.Image,
        confidence_threshold: float = 0.35,
        top_k: int = 5,
    ) -> Dict[str, Any]:
        """Classify a single cropped bird image across the 2,500-species global catalog."""
        logits = self.compute_logits(image)
        scaled = logits / max(float(self.temperature), 1e-4)
        probs = torch.softmax(scaled, dim=0)

        k = min(max(top_k, 3), len(self.catalog))
        top_probs, top_indices = torch.topk(probs, k=k)

        top_predictions: List[Dict[str, Any]] = []
        for p, idx in zip(top_probs.cpu().tolist(), top_indices.cpu().tolist()):
            sp_entry = self.catalog[idx]
            c_val = round(float(p), 4)
            top_predictions.append({
                "species": sp_entry["common_name"],
                "scientific_name": sp_entry["scientific_name"],
                "raw_species": sp_entry["common_name"],
                "confidence": c_val,
                "confidence_percent": f"{c_val * 100:.1f}%",
                "is_indian_curated": bool(sp_entry.get("is_indian_curated", False)),
            })

        top_entry = self.catalog[int(top_indices[0].item())]
        top_conf = top_predictions[0]["confidence"]

        all_probs = probs.cpu().numpy()
        entropy = 0.0
        for p in all_probs:
            if p > 1e-9:
                entropy -= float(p) * math.log(float(p))
        max_entropy = math.log(len(self.catalog)) if len(self.catalog) > 1 else 1.0
        norm_entropy = round(entropy / max_entropy, 4) if max_entropy > 0 else 0.0

        is_uncertain = (top_conf < confidence_threshold) or (norm_entropy > 0.85)
        ref_data = None
        if not is_uncertain:
            if top_entry.get("is_indian_curated"):
                ref_data = get_species_metadata(top_entry["common_name"])
            if ref_data is None:
                ref_data = {
                    "scientific_name": top_entry["scientific_name"],
                    "status_in_india": top_entry.get("status_in_india", "Global Distribution"),
                    "category": top_entry.get("category", "Global Avian Taxon"),
                    "migration_details": top_entry.get("distribution", "Global avian taxon."),
                    "iucn_status": top_entry.get("iucn_status", "See IUCN Red List"),
                    "habitat": top_entry.get("habitat", "Global avian habitat."),
                    "diet": top_entry.get("diet", "Species-specific avian diet."),
                    "reference_source": top_entry.get("reference_source", "iNaturalist Aves Taxonomy"),
                }

        return {
            "is_uncertain": is_uncertain,
            "top_species": top_entry["common_name"],
            "scientific_name": top_entry["scientific_name"],
            "raw_species": top_entry["common_name"],
            "top_confidence": top_conf,
            "confidence_percent": f"{top_conf * 100:.1f}%",
            "top_predictions": top_predictions,
            "top_3_predictions": top_predictions[:3],
            "normalized_entropy": norm_entropy,
            "temperature": self.temperature,
            "is_indian_curated": bool(top_entry.get("is_indian_curated", False)),
            "reference_data": ref_data,
        }
