"""
Deep Learning Model Architecture & Two-Stage Inference Pipeline
===============================================================
PyTorch implementation of:
1. Stage 1 — Pretrained COCO Object Detector (BirdDetector):
   Detects whether an uploaded image contains a bird before species classification,
   rejecting human-only portraits, non-bird animals (dogs, cats, cows, horses,
   elephants, etc.), and vehicles/landscapes, while supporting mixed Person+Bird
   and Multi-Bird images via bounding-box cropping.
2. Stage 2 — Fine-Grained Bird Species Classifier (BirdClassifier):
   Identifies supported Indian resident and migratory bird species and flags
   unknown, unsupported, or low-confidence species honestly.

Primary Architecture:
    - Detector: SSDLite320_MobileNet_V3_Large (COCO-pretrained object detector)
    - Classifier: EfficientNet-B0 / Pretrained 525-Species Avian Classifier
"""

import os
import json
import math
from typing import Dict, List, Tuple, Any, Optional
import numpy as np
from PIL import Image, ImageOps

# Third-party imports with graceful fallbacks
try:
    import torch
    import torch.nn as nn
    import torchvision.models as models
    import torchvision.transforms as transforms
    from torchvision.models.detection import (
        ssdlite320_mobilenet_v3_large,
        SSDLite320_MobileNet_V3_Large_Weights
    )
    from torchvision.ops import nms
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    torch = None
    nn = None
    models = None
    transforms = None
    ssdlite320_mobilenet_v3_large = None
    SSDLite320_MobileNet_V3_Large_Weights = None
    nms = None

try:
    from transformers import AutoModelForImageClassification
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

from species_data import (
    get_all_supported_species,
    get_species_metadata,
    get_canonical_species_name
)

try:
    from bioclip_engine import BioCLIPGlobalClassifier
    BIOCLIP_ENGINE_AVAILABLE = True
except ImportError:
    BioCLIPGlobalClassifier = None
    BIOCLIP_ENGINE_AVAILABLE = False

# Default classes from the Indian bird reference database
DEFAULT_INDIAN_SPECIES = get_all_supported_species()

# Exact required user-facing status messages
MSG_NO_BIRD = "No bird detected. Please upload a bird photograph."
MSG_UNCERTAIN_BIRD = "Unable to confirm a bird. Please upload a clearer image."
MSG_UNSUPPORTED_SPECIES = "Unable to confidently identify this bird. Please upload a clearer image."

MODEL_INPUT_SIZES = {
    "efficientnet_b0": 224,
    "efficientnet_b2": 260,
    "mobilenet_v2": 224,
    "resnet50": 224,
}


def get_inference_transforms(img_size: int = 224):
    """
    Aspect-preserving evaluation & inference preprocessing pipeline.
    Resizes shortest side to round(img_size / 0.875) and center-crops to img_size,
    matching validation/test preprocessing identically.
    """
    if not TORCH_AVAILABLE:
        return None
    resize_dim = int(round(img_size / 0.875))
    return transforms.Compose([
        transforms.Resize(resize_dim),
        transforms.CenterCrop(img_size),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225]
        )
    ])


def build_model(
    model_name: str = "efficientnet_b0",
    num_classes: int = len(DEFAULT_INDIAN_SPECIES),
    pretrained: bool = True,
    dropout_rate: float = 0.3
):
    """
    Build bird species recognition model with a custom classification head.
    
    Args:
        model_name: "efficientnet_b0" (primary), "mobilenet_v2", or "resnet50".
        num_classes: Number of bird species in target dataset.
        pretrained: If True, initialize backbone with ImageNet pretrained weights.
        dropout_rate: Dropout probability in classification head for regularization.
        
    Returns:
        PyTorch nn.Module model.
    """
    if not TORCH_AVAILABLE:
        raise RuntimeError("PyTorch is not installed. Please install torch and torchvision.")

    model_name = model_name.lower()
    
    if model_name == "efficientnet_b0":
        try:
            weights = models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
            model = models.efficientnet_b0(weights=weights)
        except AttributeError:
            model = models.efficientnet_b0(pretrained=pretrained)
            
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(p=dropout_rate, inplace=True),
            nn.Linear(in_features=in_features, out_features=num_classes)
        )
        model.model_type = "EfficientNet-B0"

    elif model_name == "efficientnet_b2":
        try:
            weights = models.EfficientNet_B2_Weights.DEFAULT if pretrained else None
            model = models.efficientnet_b2(weights=weights)
        except AttributeError:
            model = models.efficientnet_b2(pretrained=pretrained)

        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(p=dropout_rate, inplace=True),
            nn.Linear(in_features=in_features, out_features=num_classes)
        )
        model.model_type = "EfficientNet-B2"
        
    elif model_name == "mobilenet_v2":
        try:
            weights = models.MobileNet_V2_Weights.DEFAULT if pretrained else None
            model = models.mobilenet_v2(weights=weights)
        except AttributeError:
            model = models.mobilenet_v2(pretrained=pretrained)
            
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(p=dropout_rate, inplace=True),
            nn.Linear(in_features=in_features, out_features=num_classes)
        )
        model.model_type = "MobileNetV2"
        
    elif model_name == "resnet50":
        try:
            weights = models.ResNet50_Weights.DEFAULT if pretrained else None
            model = models.resnet50(weights=weights)
        except AttributeError:
            model = models.resnet50(pretrained=pretrained)
            
        in_features = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Dropout(p=dropout_rate, inplace=True),
            nn.Linear(in_features=in_features, out_features=num_classes)
        )
        model.model_type = "ResNet50"
        
    else:
        raise ValueError(
            f"Unsupported model architecture: {model_name}. Choose efficientnet_b0, mobilenet_v2, or resnet50."
        )
        
    return model


class BirdDetector:
    """
    Stage 1 Pretrained COCO Object Detector for Bird-vs-Non-Bird Verification.
    Kept strictly separate from the fine-grained bird species classifier.
    
    Detects 91 COCO categories including 'bird', 'person', 'cat', 'dog', 'horse',
    'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe', 'car', 'truck', etc.
    """

    NON_BIRD_ANIMALS = {
        "cat", "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe"
    }

    def __init__(self, device: Optional[Any] = None):
        self.available = False
        self.detector = None
        self.transforms = None
        self.categories: List[str] = []
        
        if not TORCH_AVAILABLE or ssdlite320_mobilenet_v3_large is None:
            return
            
        if device is not None and not isinstance(device, str):
            self.device = device
        elif isinstance(device, str) and device != "unavailable":
            self.device = torch.device(device)
        else:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        try:
            weights = SSDLite320_MobileNet_V3_Large_Weights.DEFAULT
            self.detector = ssdlite320_mobilenet_v3_large(weights=weights)
            self.detector.to(self.device)
            self.detector.eval()
            self.transforms = weights.transforms()
            self.categories = list(weights.meta.get("categories", []))
            self.available = True
        except Exception as e:
            print(f"Warning: Could not initialize COCO BirdDetector: {e}")
            self.available = False

    @staticmethod
    def compute_sharpness(image: Image.Image) -> float:
        """Compute gradient variance on a 256x256 grayscale view to detect severe blur."""
        gray = np.asarray(image.convert("L").resize((256, 256)), dtype=np.float32)
        gx = np.diff(gray, axis=1)
        gy = np.diff(gray, axis=0)
        return float(np.var(gx) + np.var(gy))

    @staticmethod
    def _deduplicate_boxes(
        boxes: List[List[float]],
        scores: List[float],
        iou_threshold: float = 0.35,
        containment_threshold: float = 0.65
    ) -> List[int]:
        """
        Deduplicate overlapping bird bounding boxes using both IoU and containment ratio
        (Intersection / Min-Area) so sub-part detections (e.g., head inside body) are merged,
        while separate birds in multi-bird photos are preserved.
        """
        if not boxes:
            return []
            
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        keep: List[int] = []
        
        for idx in order:
            b1 = boxes[idx]
            area1 = max(0.0, b1[2] - b1[0]) * max(0.0, b1[3] - b1[1])
            suppress = False
            for kept_idx in keep:
                b2 = boxes[kept_idx]
                area2 = max(0.0, b2[2] - b2[0]) * max(0.0, b2[3] - b2[1])
                
                ix1 = max(b1[0], b2[0])
                iy1 = max(b1[1], b2[1])
                ix2 = min(b1[2], b2[2])
                iy2 = min(b1[3], b2[3])
                inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
                
                if inter <= 0.0:
                    continue
                    
                union = area1 + area2 - inter
                iou = inter / union if union > 0 else 0.0
                min_area = min(area1, area2)
                containment = inter / min_area if min_area > 0 else 0.0
                
                if iou >= iou_threshold or containment >= containment_threshold:
                    suppress = True
                    break
            if not suppress:
                keep.append(idx)
                
        return keep

    def detect(
        self,
        image: Image.Image,
        confirm_threshold: float = 0.45,
        uncertain_threshold: float = 0.20
    ) -> Dict[str, Any]:
        """
        Detect whether the uploaded image contains one or more birds, non-bird objects,
        or is too blurry/uncertain to confirm a bird.
        """
        if image is not None:
            image = ImageOps.exif_transpose(image)
        if image.mode != "RGB":
            image = image.convert("RGB")
            
        sharpness = self.compute_sharpness(image)
        
        if not self.available or self.detector is None:
            return {
                "status": "UNCERTAIN_BIRD",
                "bird_detected": False,
                "detector_uncertain": True,
                "message": MSG_UNCERTAIN_BIRD,
                "bird_boxes": [],
                "detected_non_birds": [],
                "max_bird_score": 0.0,
                "sharpness": round(sharpness, 2)
            }

        input_tensor = self.transforms(image).to(self.device)
        with torch.no_grad():
            outputs = self.detector([input_tensor])[0]

        raw_labels = outputs["labels"].cpu().tolist()
        raw_scores = outputs["scores"].cpu().tolist()
        raw_boxes = outputs["boxes"].cpu().tolist()

        raw_bird_boxes: List[List[float]] = []
        raw_bird_scores: List[float] = []
        non_bird_map: Dict[str, Dict[str, Any]] = {}

        for lbl_idx, score, box in zip(raw_labels, raw_scores, raw_boxes):
            if score < 0.15:
                continue
            label_name = (
                self.categories[lbl_idx]
                if 0 <= lbl_idx < len(self.categories)
                else f"class_{lbl_idx}"
            )
            if label_name == "bird":
                raw_bird_boxes.append(box)
                raw_bird_scores.append(float(score))
            elif score >= 0.30 and label_name != "__background__":
                # Record highest-scoring instance per non-bird class for clear reporting
                if label_name not in non_bird_map or score > non_bird_map[label_name]["score"]:
                    category_type = (
                        "human" if label_name == "person"
                        else ("animal" if label_name in self.NON_BIRD_ANIMALS else "object")
                    )
                    non_bird_map[label_name] = {
                        "label": label_name,
                        "category": category_type,
                        "score": round(float(score), 4),
                        "score_percent": f"{score * 100:.1f}%",
                        "box": [round(float(c), 1) for c in box]
                    }

        detected_non_birds = sorted(
            non_bird_map.values(), key=lambda x: x["score"], reverse=True
        )
        max_non_bird_score = detected_non_birds[0]["score"] if detected_non_birds else 0.0

        # Deduplicate bird boxes
        kept_indices = self._deduplicate_boxes(raw_bird_boxes, raw_bird_scores)
        dedup_bird_boxes = [raw_bird_boxes[i] for i in kept_indices]
        dedup_bird_scores = [raw_bird_scores[i] for i in kept_indices]
        max_bird_score = dedup_bird_scores[0] if dedup_bird_scores else 0.0

        # Filter confirmed bird boxes (>= confirm_threshold)
        confirmed_birds = []
        for box, score in zip(dedup_bird_boxes, dedup_bird_scores):
            if score >= confirm_threshold:
                confirmed_birds.append({
                    "box": [round(float(c), 1) for c in box],
                    "score": round(float(score), 4),
                    "score_percent": f"{score * 100:.1f}%"
                })

        # 1. Check for uncertain / borderline / blurry bird image
        is_severely_blurry = sharpness < 20.0
        if confirmed_birds and is_severely_blurry and max_bird_score < 0.75:
            return {
                "status": "UNCERTAIN_BIRD",
                "bird_detected": False,
                "detector_uncertain": True,
                "message": MSG_UNCERTAIN_BIRD,
                "bird_boxes": [],
                "detected_non_birds": detected_non_birds,
                "max_bird_score": round(max_bird_score, 4),
                "sharpness": round(sharpness, 2)
            }

        if not confirmed_birds:
            # Borderline bird score in [uncertain_threshold, confirm_threshold)
            # without an overwhelming non-bird subject, OR severe image blur
            if (
                (uncertain_threshold <= max_bird_score < confirm_threshold and max_non_bird_score < 0.65)
                or (sharpness < 15.0 and max_non_bird_score < 0.50)
            ):
                return {
                    "status": "UNCERTAIN_BIRD",
                    "bird_detected": False,
                    "detector_uncertain": True,
                    "message": MSG_UNCERTAIN_BIRD,
                    "bird_boxes": [],
                    "detected_non_birds": detected_non_birds,
                    "max_bird_score": round(max_bird_score, 4),
                    "sharpness": round(sharpness, 2)
                }

            # Otherwise: No bird detected (human portrait, dog, cat, cow, vehicle, landscape, noise)
            return {
                "status": "NO_BIRD",
                "bird_detected": False,
                "detector_uncertain": False,
                "message": MSG_NO_BIRD,
                "bird_boxes": [],
                "detected_non_birds": detected_non_birds,
                "max_bird_score": round(max_bird_score, 4),
                "sharpness": round(sharpness, 2)
            }

        # Confirmed bird(s) present (single bird, person + bird, or multiple birds)
        return {
            "status": "BIRD_CONFIRMED",
            "bird_detected": True,
            "detector_uncertain": False,
            "message": f"Detected {len(confirmed_birds)} bird(s) in photograph.",
            "bird_boxes": confirmed_birds,
            "detected_non_birds": detected_non_birds,
            "max_bird_score": round(max_bird_score, 4),
            "sharpness": round(sharpness, 2)
        }


class BirdClassifier:
    """
    Two-Stage Bird Species Recognition Pipeline:
    1. Stage 1 (self.detector): Pretrained COCO BirdDetector verifies whether one or more
       birds are present before classification.
    2. Stage 2 (self.model): Fine-grained Bird Species Classifier identifies supported
       Indian resident and migratory bird species on each confirmed bird region.
    """
    
    def __init__(
        self,
        weights_path: Optional[str] = None,
        mapping_path: Optional[str] = None,
        model_name: str = "efficientnet_b0",
        device: Optional[str] = None,
        enable_global: bool = True,
    ):
        self.model_name = model_name
        self.weights_path = weights_path
        self.is_fine_tuned = False
        self.is_hf_model = False
        self.temperature = 1.0
        self.img_size = MODEL_INPUT_SIZES.get(model_name.lower(), 224)
        self.recommended_threshold = 0.50
        self.weights_status_message = ""
        
        if TORCH_AVAILABLE:
            if device:
                self.device = torch.device(device)
            else:
                self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = "unavailable"
            
        self.model = None
        self.classes: List[str] = []
        self._initialize_model(mapping_path)
        self.transform = get_inference_transforms(self.img_size)
        self.num_classes = len(self.classes)
        
        # Initialize separate Stage 1 COCO object detector
        self.detector = BirdDetector(device=self.device if TORCH_AVAILABLE else None)

        # Initialize BioCLIP Global Avian Recognizer (2,502 worldwide species)
        self.global_classifier = None
        if enable_global and BIOCLIP_ENGINE_AVAILABLE and BioCLIPGlobalClassifier is not None:
            cand_bio = BioCLIPGlobalClassifier(device=str(self.device) if TORCH_AVAILABLE else None)
            if cand_bio.available:
                self.global_classifier = cand_bio
                self.weights_status_message += f" + BioCLIP Global ({len(cand_bio.catalog)} worldwide species)"
        
    def _load_classes(self, mapping_path: Optional[str]) -> List[str]:
        """Load class names from a JSON file or use default Indian species."""
        if mapping_path and os.path.exists(mapping_path):
            try:
                with open(mapping_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return data
                    elif isinstance(data, dict):
                        if all(isinstance(v, int) for v in data.values()):
                            inv_map = {v: k for k, v in data.items()}
                            return [inv_map[i] for i in range(len(inv_map))]
                        return list(data.values())
            except Exception as e:
                print(f"Warning: Failed to load class mapping from {mapping_path}: {e}")
                
        return DEFAULT_INDIAN_SPECIES

    def _initialize_model(self, mapping_path: Optional[str]):
        """Build or load a genuine fine-grained bird classification model."""
        if not TORCH_AVAILABLE:
            self.weights_status_message = "PyTorch is not installed in the environment."
            return

        base_dir = os.path.dirname(os.path.abspath(__file__))

        # Auto-discover best fine-tuned Indian bird checkpoint if none explicitly supplied
        if not self.weights_path:
            meta_file = os.path.join(base_dir, "models", "best_model_meta.json")
            if os.path.exists(meta_file):
                try:
                    with open(meta_file, "r", encoding="utf-8") as f:
                        best_meta = json.load(f)
                    cand_ckpt = best_meta.get("checkpoint_path")
                    if cand_ckpt and not os.path.isabs(cand_ckpt):
                        cand_ckpt = os.path.join(base_dir, cand_ckpt)
                    if cand_ckpt and os.path.exists(cand_ckpt):
                        self.weights_path = cand_ckpt
                        self.model_name = best_meta.get("model_name", self.model_name)
                except Exception:
                    pass
            if not self.weights_path:
                for cand_name, m_name in [
                    ("efficientnet_b0_indian_birds.pth", "efficientnet_b0"),
                    ("efficientnet_b2_indian_birds.pth", "efficientnet_b2"),
                    ("resnet50_indian_birds.pth", "resnet50"),
                ]:
                    cand = os.path.join(base_dir, "models", cand_name)
                    if os.path.exists(cand):
                        self.weights_path = cand
                        self.model_name = m_name
                        break

        # Strategy A: Load custom fine-tuned Indian Bird Checkpoint
        if self.weights_path and os.path.exists(self.weights_path):
            try:
                checkpoint = torch.load(self.weights_path, map_location=self.device, weights_only=False)
                if isinstance(checkpoint, dict) and checkpoint.get("classes"):
                    self.classes = list(checkpoint["classes"])
                else:
                    self.classes = self._load_classes(mapping_path)

                ckpt_arch = (
                    checkpoint.get("model_type", self.model_name)
                    if isinstance(checkpoint, dict) else self.model_name
                ).lower().replace("-", "_")
                self.model_name = ckpt_arch
                self.img_size = int(checkpoint.get("img_size", MODEL_INPUT_SIZES.get(ckpt_arch, 224))) if isinstance(checkpoint, dict) else MODEL_INPUT_SIZES.get(ckpt_arch, 224)
                self.temperature = float(checkpoint.get("temperature", 1.0)) if isinstance(checkpoint, dict) else 1.0
                self.recommended_threshold = float(checkpoint.get("recommended_threshold", 0.50)) if isinstance(checkpoint, dict) else 0.50

                self.model = build_model(
                    model_name=ckpt_arch,
                    num_classes=len(self.classes),
                    pretrained=False
                )
                if isinstance(checkpoint, dict) and "state_dict" in checkpoint:
                    self.model.load_state_dict(checkpoint["state_dict"])
                elif isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
                    self.model.load_state_dict(checkpoint["model_state_dict"])
                else:
                    self.model.load_state_dict(checkpoint)
                self.model.to(self.device)
                self.model.eval()
                self.is_fine_tuned = True
                self.is_hf_model = False
                self.weights_status_message = (
                    f"Fine-tuned {ckpt_arch} ({len(self.classes)} Indian species, T={self.temperature:.2f}) "
                    f"from {os.path.basename(self.weights_path)}"
                )
                return
            except Exception as e:
                print(f"Warning: Could not load weights from {self.weights_path}: {e}")

        # Strategy B: Load pretrained 525-species fallback (with native image_size)
        hf_dir = os.path.join(base_dir, "models", "pretrained_bird_model")
        hf_config = os.path.join(hf_dir, "config.json")
        hf_weights = os.path.join(hf_dir, "model.safetensors")
        
        if TRANSFORMERS_AVAILABLE and os.path.exists(hf_config) and os.path.exists(hf_weights):
            try:
                with open(hf_config, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                id2label = cfg.get("id2label", {})
                self.classes = [id2label[str(i)] for i in range(len(id2label))]
                self.img_size = int(cfg.get("image_size", 260))
                self.temperature = 1.0
                self.model = AutoModelForImageClassification.from_pretrained(hf_dir)
                self.model.to(self.device)
                self.model.eval()
                self.is_fine_tuned = True
                self.is_hf_model = True
                self.weights_status_message = (
                    "Fallback Pretrained Classifier (525 Global Taxa, uncalibrated for Indian subset)"
                )
                return
            except Exception as e:
                print(f"Warning: Failed to load pretrained bird model from {hf_dir}: {e}")

        # Strategy C: Untrained baseline model (explicitly flagged as untrained)
        self.classes = self._load_classes(mapping_path)
        try:
            self.model = build_model(
                model_name=self.model_name,
                num_classes=len(self.classes),
                pretrained=True
            )
            self.model.to(self.device)
            self.model.eval()
            self.is_fine_tuned = False
            self.is_hf_model = False
            self.weights_status_message = (
                "Untrained Classification Head: Model weights for bird classes have not been fine-tuned yet."
            )
        except Exception as e:
            self.model = None
            self.weights_status_message = f"Error initializing model: {str(e)}"

    @staticmethod
    def _crop_bird_region(image: Image.Image, box: List[float], pad_ratio: float = 0.12) -> Image.Image:
        """Crop around a detected bird bounding box with context padding."""
        w, h = image.size
        x1, y1, x2, y2 = box
        bw = max(1.0, x2 - x1)
        bh = max(1.0, y2 - y1)
        px = bw * pad_ratio
        py = bh * pad_ratio
        cx1 = max(0, int(round(x1 - px)))
        cy1 = max(0, int(round(y1 - py)))
        cx2 = min(w, int(round(x2 + px)))
        cy2 = min(h, int(round(y2 + py)))
        if cx2 <= cx1 or cy2 <= cy1:
            return image
        return image.crop((cx1, cy1, cx2, cy2))

    def _classify_single_region(
        self,
        region_img: Image.Image,
        confidence_threshold: float,
        top_k: int
    ) -> Dict[str, Any]:
        """Run the Stage 2 calibrated bird species classifier on a single image/crop."""
        if region_img.mode != "RGB":
            region_img = region_img.convert("RGB")
            
        input_tensor = self.transform(region_img).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            if self.is_hf_model:
                outputs = self.model(input_tensor)
                logits = outputs.logits
            else:
                logits = self.model(input_tensor)
            scaled_logits = logits / max(float(self.temperature), 1e-4)
            probabilities = torch.softmax(scaled_logits, dim=1).squeeze(0)
            
        k_actual = min(max(top_k, 3), self.num_classes)
        top_probs, top_indices = torch.topk(probabilities, k=k_actual)
        
        top_predictions = []
        seen_names = set()
        for prob, idx in zip(top_probs.cpu().tolist(), top_indices.cpu().tolist()):
            raw_species = self.classes[idx]
            canonical_name = get_canonical_species_name(raw_species)
            if canonical_name in seen_names:
                continue
            seen_names.add(canonical_name)
            c_val = round(float(prob), 4)
            top_predictions.append({
                "species": canonical_name,
                "raw_species": raw_species,
                "confidence": c_val,
                "confidence_percent": f"{c_val * 100:.1f}%"
            })
            if len(top_predictions) >= top_k:
                break
            
        top_pred = top_predictions[0]
        top_species = top_pred["species"]
        raw_top_species = top_pred["raw_species"]
        top_confidence = top_pred["confidence"]
        
        # Normalized Shannon Entropy on calibrated probabilities
        all_probs = probabilities.cpu().numpy()
        entropy = 0.0
        for p in all_probs:
            if p > 1e-9:
                entropy -= p * math.log(p)
                
        max_entropy = math.log(self.num_classes) if self.num_classes > 1 else 1.0
        normalized_entropy = round(entropy / max_entropy, 4) if max_entropy > 0 else 0.0
        
        # Strictly require supported Indian bird taxon AND confidence >= threshold AND low entropy
        reference_data = get_species_metadata(top_species)
        is_supported_indian_taxon = reference_data is not None
        is_uncertain = (
            (not is_supported_indian_taxon)
            or (top_confidence < confidence_threshold)
            or (normalized_entropy > 0.85)
        )
        
        if is_uncertain:
            status_message = MSG_UNSUPPORTED_SPECIES
            reference_data = None
        else:
            status_message = "Species Identified with High Confidence"

        indian_result = {
            "is_uncertain": is_uncertain,
            "status_message": status_message,
            "top_species": top_species,
            "raw_species": raw_top_species,
            "top_confidence": top_confidence,
            "confidence_percent": f"{top_confidence * 100:.1f}%",
            "top_predictions": top_predictions,
            "top_3_predictions": top_predictions[:3],
            "normalized_entropy": normalized_entropy,
            "temperature": self.temperature,
            "reference_data": reference_data,
            "model_source": f"{self.model_name} (Indian Specialist)",
        }

        if self.global_classifier is None or not self.global_classifier.available:
            return indian_result

        bio_res = self.global_classifier.predict_region(
            region_img,
            confidence_threshold=confidence_threshold,
            top_k=top_k,
        )
        bio_is_confident = not bio_res["is_uncertain"]
        required_non_indian_conf = (
            max(0.75, confidence_threshold)
            if (not indian_result["is_uncertain"] and indian_result["top_confidence"] >= 0.70)
            else confidence_threshold
        )
        strong_global_override = bio_is_confident and (
            ((not bio_res["is_indian_curated"]) and (bio_res["top_confidence"] >= required_non_indian_conf))
            or (bio_res["top_confidence"] >= 0.90)
        )

        if strong_global_override:
            bio_uncertain = bio_res["is_uncertain"]
            return {
                "is_uncertain": bio_uncertain,
                "status_message": MSG_UNSUPPORTED_SPECIES if bio_uncertain else "Species Identified (Global BioCLIP)",
                "top_species": bio_res["top_species"],
                "raw_species": bio_res["raw_species"],
                "top_confidence": bio_res["top_confidence"],
                "confidence_percent": bio_res["confidence_percent"],
                "top_predictions": bio_res["top_predictions"],
                "top_3_predictions": bio_res["top_3_predictions"],
                "normalized_entropy": bio_res["normalized_entropy"],
                "temperature": bio_res["temperature"],
                "reference_data": bio_res["reference_data"],
                "model_source": "BioCLIP Global (2,502 Species)",
            }

        if not indian_result["is_uncertain"]:
            return indian_result

        bio_uncertain = bio_res["is_uncertain"]
        return {
            "is_uncertain": bio_uncertain,
            "status_message": MSG_UNSUPPORTED_SPECIES if bio_uncertain else "Species Identified (Global BioCLIP)",
            "top_species": bio_res["top_species"],
            "raw_species": bio_res["raw_species"],
            "top_confidence": bio_res["top_confidence"],
            "confidence_percent": bio_res["confidence_percent"],
            "top_predictions": bio_res["top_predictions"],
            "top_3_predictions": bio_res["top_3_predictions"],
            "normalized_entropy": bio_res["normalized_entropy"],
            "temperature": bio_res["temperature"],
            "reference_data": bio_res["reference_data"],
            "model_source": "BioCLIP Global (2,502 Species)",
        }

    def predict(
        self,
        image: Image.Image,
        confidence_threshold: float = 0.50,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Run the complete Two-Stage Recognition Pipeline on a PIL image:
        Stage 1: Detect whether the uploaded image contains a bird (COCO Object Detector).
        Stage 2: If one or more birds are confirmed, classify each bird region.
        """
        if not TORCH_AVAILABLE or self.model is None:
            return {
                "error": True,
                "message": f"Model unavailable: {self.weights_status_message}",
                "bird_detected": False,
                "detector_uncertain": True,
                "detection_status": "ERROR",
                "is_uncertain": True,
                "can_accept_biodiversity": False,
                "status_message": MSG_UNSUPPORTED_SPECIES,
                "top_species": "System Unavailable",
                "raw_species": "System Unavailable",
                "top_confidence": 0.0,
                "confidence_percent": "0.0%",
                "top_predictions": [],
                "detected_birds": [],
                "detected_non_birds": [],
                "normalized_entropy": 0.0,
                "reference_data": None,
                "is_fine_tuned": False,
                "weights_status": self.weights_status_message
            }
            
        if not self.is_fine_tuned:
            return {
                "error": False,
                "bird_detected": False,
                "detector_uncertain": True,
                "detection_status": "UNTRAINED",
                "is_uncertain": True,
                "can_accept_biodiversity": False,
                "status_message": "Untrained classification head — fine-tuned weights required for genuine predictions.",
                "top_species": "Untrained Model",
                "raw_species": "Untrained Model",
                "top_confidence": 0.0,
                "confidence_percent": "0.0%",
                "top_predictions": [],
                "detected_birds": [],
                "detected_non_birds": [],
                "normalized_entropy": 1.0,
                "reference_data": None,
                "is_fine_tuned": False,
                "weights_status": self.weights_status_message
            }
            
        if image is not None:
            image = ImageOps.exif_transpose(image)
        if image.mode != "RGB":
            image = image.convert("RGB")
            
        # =====================================================================
        # STAGE 1: BIRD-VS-NON-BIRD OBJECT DETECTION
        # =====================================================================
        det_result = self.detector.detect(image)
        det_status = det_result["status"]
        detected_non_birds = det_result["detected_non_birds"]
        
        if det_status == "NO_BIRD":
            return {
                "error": False,
                "bird_detected": False,
                "detector_uncertain": False,
                "detection_status": "NO_BIRD",
                "is_uncertain": True,
                "can_accept_biodiversity": False,
                "status_message": MSG_NO_BIRD,
                "top_species": "No Bird Detected",
                "raw_species": "No Bird Detected",
                "top_confidence": 0.0,
                "confidence_percent": "0.0%",
                "top_predictions": [],
                "detected_birds": [],
                "detected_non_birds": detected_non_birds,
                "max_bird_detection_score": det_result["max_bird_score"],
                "normalized_entropy": 1.0,
                "reference_data": None,
                "is_fine_tuned": self.is_fine_tuned,
                "weights_status": self.weights_status_message
            }
            
        if det_status == "UNCERTAIN_BIRD":
            return {
                "error": False,
                "bird_detected": False,
                "detector_uncertain": True,
                "detection_status": "UNCERTAIN_BIRD",
                "is_uncertain": True,
                "can_accept_biodiversity": False,
                "status_message": MSG_UNCERTAIN_BIRD,
                "top_species": "Uncertain Bird Detection",
                "raw_species": "Uncertain Bird Detection",
                "top_confidence": det_result["max_bird_score"],
                "confidence_percent": f"{det_result['max_bird_score'] * 100:.1f}%",
                "top_predictions": [],
                "detected_birds": [],
                "detected_non_birds": detected_non_birds,
                "max_bird_detection_score": det_result["max_bird_score"],
                "normalized_entropy": 1.0,
                "reference_data": None,
                "is_fine_tuned": self.is_fine_tuned,
                "weights_status": self.weights_status_message
            }
            
        # =====================================================================
        # STAGE 2: FINE-GRAINED SPECIES CLASSIFICATION PER DETECTED BIRD
        # =====================================================================
        bird_boxes = det_result["bird_boxes"]
        has_non_bird_objects = len(detected_non_birds) > 0
        is_multi_bird = len(bird_boxes) > 1
        
        detected_birds: List[Dict[str, Any]] = []
        
        for idx, b_info in enumerate(bird_boxes):
            box = b_info["box"]
            det_score = b_info["score"]
            crop_img = self._crop_bird_region(image, box, pad_ratio=0.14)
            chosen_res = self._classify_single_region(crop_img, confidence_threshold, top_k)
                
            detected_birds.append({
                "bird_index": idx + 1,
                "box": box,
                "detection_score": det_score,
                "detection_percent": b_info["score_percent"],
                **chosen_res
            })
            
        # Select primary bird result (prefer supported high-confidence bird if present)
        supported_birds = [b for b in detected_birds if not b["is_uncertain"]]
        primary_bird = supported_birds[0] if supported_birds else detected_birds[0]
        
        overall_is_uncertain = len(supported_birds) == 0
        overall_status_msg = (
            MSG_UNSUPPORTED_SPECIES
            if overall_is_uncertain
            else primary_bird["status_message"]
        )
        
        return {
            "error": False,
            "bird_detected": True,
            "detector_uncertain": False,
            "detection_status": "BIRD_CONFIRMED",
            "is_uncertain": overall_is_uncertain,
            "can_accept_biodiversity": len(supported_birds) > 0,
            "status_message": overall_status_msg,
            "top_species": (
                primary_bird["top_species"]
                if not overall_is_uncertain
                else MSG_UNSUPPORTED_SPECIES
            ),
            "raw_species": primary_bird["raw_species"],
            "top_confidence": primary_bird["top_confidence"],
            "confidence_percent": primary_bird["confidence_percent"],
            "top_predictions": primary_bird["top_predictions"],
            "detected_birds": detected_birds,
            "detected_non_birds": detected_non_birds,
            "max_bird_detection_score": det_result["max_bird_score"],
            "normalized_entropy": primary_bird["normalized_entropy"],
            "reference_data": primary_bird["reference_data"],
            "model_source": primary_bird.get("model_source", self.model_name),
            "is_fine_tuned": self.is_fine_tuned,
            "weights_status": self.weights_status_message
        }


def save_checkpoint(
    model: Any,
    classes: List[str],
    filepath: str,
    epoch: int = 0,
    metrics: Optional[Dict[str, float]] = None,
    temperature: float = 1.0,
    img_size: int = 224,
    recommended_threshold: float = 0.50,
):
    """
    Save trained model weights along with species mapping, calibration temperature,
    input resolution, and training metadata.
    """
    if not TORCH_AVAILABLE:
        raise RuntimeError("PyTorch is not available.")
        
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    
    checkpoint = {
        "model_type": getattr(model, "model_type", "EfficientNet-B0"),
        "state_dict": model.state_dict(),
        "classes": classes,
        "epoch": epoch,
        "temperature": float(temperature),
        "img_size": int(img_size),
        "recommended_threshold": float(recommended_threshold),
        "metrics": metrics or {}
    }
    
    torch.save(checkpoint, filepath)
    
    mapping_path = filepath.rsplit(".", 1)[0] + "_species.json"
    with open(mapping_path, "w", encoding="utf-8") as f:
        json.dump(classes, f, indent=2)
        
    print(f"Model checkpoint saved successfully to {filepath}")
    print(f"Species mapping saved to {mapping_path}")
