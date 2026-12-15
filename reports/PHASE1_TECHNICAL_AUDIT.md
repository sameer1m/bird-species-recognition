# Phase 1: Complete Technical Audit Report

**Project:** BIRD VISION AI / Bird Species Recognition  
**Backup Location:** `backups/pre_rebuild_20261209/`  
**Audit Scope:** Full inspection of source code, model artifacts, weights, class mappings, preprocessing, training/evaluation scripts, and inference outputs.

---

## 1. Existing Inventory Inspected

| Component | Path | Observed State |
| :--- | :--- | :--- |
| Inference & Model Architecture | `model.py` | Two-stage pipeline: Stage 1 COCO `ssdlite320_mobilenet_v3_large` detector (`BirdDetector`) + Stage 2 classifier (`BirdClassifier`) |
| Training Script | `train.py` | 2-phase transfer learning script (`efficientnet_b0`, `mobilenet_v2`, `resnet50`) — **never executed** (no trained `.pth` checkpoint exists) |
| Evaluation Script | `evaluate.py` | Evaluates `.pth` checkpoint on an `ImageFolder` test directory |
| Species Knowledge DB | `species_data.py` | 33 Indian species in `INDIAN_BIRDS_DATABASE` + `SPECIES_EXTENDED_DOSSIERS` + `TAXONOMIC_ALIASES` |
| Biodiversity Engine | `biodiversity.py` | Richness ($S$), Relative Abundance ($p_i$), Shannon ($H'$), Evenness ($J'$), Simpson ($D$, $1-D$, $1/D$) |
| Pretrained Model Artifacts | `models/pretrained_bird_model/` | `config.json` + `model.safetensors` (34.1 MB) — `google/efficientnet-b2` with **525 global bird classes** (`image_size: 260`) |
| Fine-Tuned Indian Checkpoint | `models/efficientnet_b0_indian_birds.pth` | **Missing** (does not exist on disk) |
| Training Dataset | `data/indian_birds/` | **Missing** (`data/` contains only `analysis_history.db`) |
| Sample Images | `sample_images/` & `assets/` | 16 files in `sample_images/`, 8 files in `assets/` |
| Web Frontend | `app.py`, `views/`, `ui_styles.py` | Streamlit application (`streamlit==1.65.0`); FastAPI and OpenCV are not yet installed in `venv` |

---

## 2. Root Causes Discovered for Poor Accuracy & Unreliable Confidence

### 2.1 Absence of Indian Bird Training Dataset & Fine-Tuned Weights
- `BirdClassifier._initialize_model()` (`model.py:465–509`) looks for `models/efficientnet_b0_indian_birds.pth`. Because that file does not exist and `data/indian_birds/` does not exist, the app silently falls back to `models/pretrained_bird_model/` (a 525-class global `EfficientNet-B2` checkpoint).
- Out of the **33 Indian species** in `INDIAN_BIRDS_DATABASE`:
  - Only **7 species** have an exact class match in the 525-class model (`Coppersmith Barbet`, `Demoiselle Crane`, `House Sparrow`, `Indian Roller`, `Northern Shoveler`, `Osprey`, `Peregrine Falcon`), plus `PEACOCK` (`Indian Peafowl`) = **8 valid classes**.
  - **18 species** (`Common Myna`, `Bar-headed Goose`, `Asian Koel`, `Black Drongo`, `Indian Robin`, `Jungle Babbler`, `Spotted Dove`, `Brahminy Kite`, `Cattle Egret`, `Shikra`, `Greater Coucal`, `Rosy Starling`, `Amur Falcon`, `Ruff`, `Siberian Stonechat`, `Bluethroat`, `Yellow Wagtail`, `Black-tailed Godwit`) have **no corresponding class** in the 525-class model (note: `MYNA` exists in `config.json` at ID 351, not mapped in `TAXONOMIC_ALIASES`).

### 2.2 Biologically Invalid `TAXONOMIC_ALIASES` & Probability Inflation (`species_data.py`, `model.py`)
- `species_data.py:380–408` maps visually or taxonomically distinct species onto Indian species names:
  - `RED WISKERED BULBUL` (*Pycnonotus jocosus*) → `Red-vented Bulbul` (*Pycnonotus cafer*)
  - `ALEXANDRINE PARAKEET` (*Psittacula eupatria*) → `Rose-ringed Parakeet` (*Psittacula krameri*)
  - `AMERICAN FLAMINGO` (*Phoenicopterus ruber*) → `Greater Flamingo` (*Phoenicopterus roseus*)
  - `BAIKAL TEAL` (*Sibirionetta formosa*) → `Common Teal` (*Anas crecca*)
  - `MALABAR HORNBILL` → `Indian Grey Hornbill`
  - `CRIMSON SUNBIRD` → `Purple Sunbird`
  - **7 different kingfisher classes** (`PYGMY`, `CRESTED`, `BELTED`, `STORK BILLED`, `MALACHITE`, `WOODLAND`, `RUFOUS`) → `White-throated Kingfisher`.
- `model.py:577–590` **sums probabilities** across all raw classes mapped to the same canonical name (`agg_map[canonical_name]["confidence"] += float(prob)`), artificially inflating confidence. For example, on `sample_kingfisher.jpg` (actually a Common Kingfisher *Alcedo atthis*), `PYGMY KINGFISHER` (54.9%) + `MALACHITE KINGFISHER` (29.5%) + others were summed to **91.1%** and mislabeled as `White-throated Kingfisher`.

### 2.3 Preprocessing Mismatch (`model.py:69–83` vs `config.json`)
- `models/pretrained_bird_model/config.json` specifies `"_name_or_path": "google/efficientnet-b2"` and `"image_size": 260`.
- `model.py:77` hardcodes `transforms.Resize((224, 224))` (squashing aspect ratio and shrinking below the model's 260×260 native resolution).
- Empirical check on `sample_images/` with ImageNet normalization (`task-164`):
  - `test_shoveler.jpg` at **224×224**: misclassified as **`TEAL DUCK` (62.0%)** vs `NORTHERN SHOVELER` (28.5%).
  - `test_shoveler.jpg` at **260×260**: correctly classified as **`NORTHERN SHOVELER` (77.4%)**.
  - `sample_indian_peafowl.jpg`: `74.3%` (224) → **`92.7%`** (260).
  - `test_crane.jpg`: `40.6%` (224) → **`68.7%`** (260).

### 2.4 Inference Overconfidence & Unsupported-Class Leak (`model.py:621–643, 787–792`)
- `model.py:787–792` compares `full_res` and `crop_res` and picks whichever has **higher raw softmax confidence**, systematically biasing toward overconfident predictions.
- `model.py:621–625` only rejects non-Indian species if `top_confidence < 0.75`. Any foreign bird from the 525-class model with `>= 75%` confidence is accepted with generic fallback metadata (`"Observed Avian Taxon"`).
- No temperature scaling or validation-derived calibration exists; raw softmax probabilities are displayed directly as confidence.

### 2.5 Training & Data-Splitting Flaws (`train.py`, `evaluate.py`)
- `train.py:139–146` duplicates identical images across `val` and `test` (when `n == 2`) or across `train`, `val`, and `test` (when `n == 1`), causing **direct data leakage**.
- No SHA-256 / perceptual duplicate check or photographer/observation group splitting before split creation.
- `train.py:423` evaluates the **final epoch model** on `test_loader` rather than reloading the **best validation checkpoint** saved at line 409.
- Uses `Adam` instead of `AdamW`, lacks class-imbalance loss weighting or weighted sampling, lacks early stopping, and performs no probability calibration or ECE evaluation.
- `evaluate.py:116` slices `classes[:len(set(all_targets + all_preds))]`, which breaks label alignment if any class index is absent from a test batch.

### 2.6 Mislabeled Sample Assets (`sample_images/`, `assets/`)
- Visual inspection via `read_file` revealed:
  - `sample_common_myna.jpg` (and `assets/sample_myna.jpg`) depicts a **Blue-and-Gold Macaw**, NOT a Common Myna.
  - `sample_kingfisher.jpg` (and `assets/sample_kingfisher.jpg`) depicts a **Common Kingfisher (*Alcedo atthis*)**, NOT a White-throated Kingfisher (*Halcyon smyrnensis*).
  - `assets/hero_bird.jpg` depicts a green parrotlet/parakeet.

---

## 3. Baseline Test Metrics (Current Pipeline Before Rebuild)
Observed on `sample_images/` (`task-158`, threshold `0.50`):
- Non-bird rejections (`test_human.jpg`, `test_dog.jpg`, `test_cat.jpg`, `test_cow.jpg`, `test_car.jpg`, `sample_unknown_noise.jpg`): `6/6` rejected (`NO_BIRD`).
- Blurred frame (`test_blurry_unclear.jpg`): rejected (`UNCERTAIN_BIRD`, 24.3%).
- Unsupported bird (`sample_bar_headed_goose.jpg`): flagged uncertain (`TRUMPTER SWAN`, 36.2%).
- Mislabeled `sample_common_myna.jpg` (actually Macaw): flagged uncertain (`ORANGE BRESTED BUNTING`, 26.9%).
- `sample_kingfisher.jpg` (Common Kingfisher): **misattributed** as `White-throated Kingfisher` at **91.1%** due to invalid alias aggregation.
- True held-out test set evaluation: **Not possible previously because 0 training/test dataset files existed in `data/`.**
