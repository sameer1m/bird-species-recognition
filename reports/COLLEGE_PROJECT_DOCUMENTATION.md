# WingWatch AI — College Project Technical Evaluation Package

**Project Title:** WingWatch AI — Global Bird Recognition & Biodiversity Platform  
**Alignment:** UN Sustainable Development Goal 15 — Life on Land  

---

## 1. Problem Statement
India supports over 1,350 resident and migratory bird species, making avian communities key bio-indicators of forest, grassland, and wetland ecosystem health. Traditional manual bird surveys require specialized taxonomic expertise, are difficult to scale geographically, and suffer from subjective observer variance. Existing student prototypes often fail in practice because they use generic global classifiers without local species calibration, leak data across splits, or output overconfident predictions on non-bird or ambiguous photographs.

## 2. Project Objectives
1. Audit and eliminate root causes of poor prediction accuracy and miscalibrated confidence in the baseline prototype.
2. Curate a verified, openly licensed, leakage-free Indian bird dataset across 33 resident and migratory species.
3. Implement a reproducible two-stage transfer learning pipeline (`AdamW`, class weights, differential fine-tuning, early stopping) and benchmark `EfficientNet-B0` vs `EfficientNet-B2`.
4. Calibrate output probabilities via validation temperature scaling and establish an evidence-based abstention threshold.
5. Deploy the verified AI engine in a modern **FastAPI + React + TypeScript + SQLite** platform with Species Explorer, Biodiversity Analytics, Analysis History, and ReportLab PDF export.

## 3. Existing System Limitations (Discovered in Phase 1 Audit)
1. **Missing Training Data & Weights:** No Indian bird dataset (`data/indian_birds/`) or fine-tuned `.pth` weights existed; the app silently fell back to a 525-class global checkpoint missing 18 of the 33 Indian species.
2. **Biologically Invalid Label Aliases:** `TAXONOMIC_ALIASES` merged distinct species (e.g., *Red-whiskered Bulbul* → *Red-vented Bulbul*, *Alexandrine Parakeet* → *Rose-ringed Parakeet*, and 7 different kingfishers → *White-throated Kingfisher*) and summed probabilities across them, artificially inflating confidence (e.g., `91.1%` wrong identification on a Common Kingfisher).
3. **Preprocessing Mismatch:** `model.py` forced `224×224` squashed resizing on a `260×260` `EfficientNet-B2` checkpoint (`test_shoveler.jpg` misclassified as `Teal Duck` at 224px vs `Northern Shoveler` at 260px).
4. **Data Leakage & Missing Calibration in `train.py`:** `train.py` duplicated samples across `val`/`test` for small classes (`n <= 2`), evaluated the final epoch instead of the best checkpoint, and had no temperature scaling or ECE measurement.
5. **Mislabeled Sample Assets:** `sample_common_myna.jpg` depicted a Blue-and-Gold Macaw and `sample_kingfisher.jpg` depicted a Common Kingfisher (*Alcedo atthis*).

## 4. Proposed System & Architecture
The rebuilt platform separates visual detection, fine-grained species classification, calibration, and ornithological knowledge:
- **Stage 1 — Bird Detector (`BirdDetector`):** COCO-pretrained `ssdlite320_mobilenet_v3_large` detects birds, crops padded bounding boxes (`pad_ratio=0.14`), and rejects human portraits, domestic mammals, vehicles, and blurry/empty frames.
- **Stage 2 — Calibrated Species Classifier (`BirdClassifier`):** Fine-tuned `EfficientNet-B2` (`260×260` aspect-preserving `Resize(297) + CenterCrop(260)`) classifies the cropped bird region across 33 Indian species, applies validation-fitted Temperature Scaling (`T = 0.7039`), and abstains when confidence `< 0.50` or normalized entropy `> 0.85`.
- **Knowledge Layer (`species_data.py`):** Decoupled database providing IUCN status, habitat, diet, distribution, and BNHS/eBird citations.
- **Full-Stack Web Platform:** Python **FastAPI** backend (`backend/main.py`) + **SQLite** persistence (`history_store.py`) + **ReportLab** PDF reports (`report_generator.py`) + **React / TypeScript / Tailwind CSS / Framer Motion / Recharts** frontend (`frontend/`).

## 5. Dataset Description & Preprocessing
- **Source:** Research-Grade iNaturalist observations strictly filtered to open licenses (`cc0`, `cc-by`, `cc-by-sa`). Provenance stored in `data/dataset_manifest.csv`.
- **Dataset Size:** `1,192` clean images across `33` species (`34–45` images/species; `3` perceptual near-duplicates removed via `dHash`; `853` images localized with Stage 1 COCO bird crops).
- **Leakage-Free Split:** Grouped by `user_id` (photographer) and `observation_id` into `846` Train (70%), `173` Validation (15%), and `173` Held-Out Test (15%), verified `0` SHA-256 hash overlap across splits.
- **Augmentation (Train Only):** `RandomResizedCrop(scale=0.75–1.0)`, `RandomHorizontalFlip(0.5)`, `RandomRotation(12°)`, `ColorJitter(0.15, 0.15, 0.12)`, `RandomErasing(0.15)`.

## 6. Model Architecture, Training & Evaluation Methodology
- **Stage 1 (5 epochs):** Frozen backbone, `AdamW (lr=1.5e-3, weight_decay=1e-2)`, class-weighted `CrossEntropyLoss(label_smoothing=0.05)`, cosine schedule.
- **Stage 2 (up to 10 epochs, early stopping patience=4):** Unfrozen backbone with differential `AdamW` learning rates (`lr_backbone=2e-4`, `lr_head=5e-4`), `CosineAnnealingLR`, best validation macro-F1 checkpoint selection.
- **Calibration (Validation Set Only):** Scalar Temperature Scaling via bounded NLL minimization (`scipy.optimize.minimize_scalar`), ECE/Brier measurement, and selective-accuracy threshold sweep.

## 7. Actual Experimental Results (Held-Out Test Set, N = 173)
| Metric | `EfficientNet-B0` (224×224) | `EfficientNet-B2` (260×260, Selected) |
| :--- | :---: | :---: |
| Validation Top-1 Accuracy | 66.47% | **73.99%** |
| Validation Macro F1 | 0.6680 | **0.7472** |
| **Test Top-1 Accuracy** | 63.01% | **63.58%** |
| **Test Top-3 Accuracy** | 81.50% | **84.39%** |
| **Test Top-5 Accuracy** | 86.71% | **90.75%** |
| **Test Macro F1 / Weighted F1** | 0.6141 / 0.6165 | **0.6276 / 0.6289** |
| Fitted Temperature ($T$) | 0.8236 | **0.7039** |
| Test ECE (Uncalibrated → Calibrated) | 0.1084 → 0.0751 | 0.1148 → **0.0547** |
| Test Brier Score (Before → After) | 0.5130 → 0.5019 | 0.4998 → **0.4740** |
| Selective Test Accuracy @ Threshold 0.50 | 78.70% (62.4% cov) | **81.42% (65.3% cov)** |

### Diagnostic Plots Generated
- Training & Validation Curves: `reports/curves_efficientnet_b0.png`, `reports/curves_efficientnet_b2.png`
- Held-Out Test Confusion Matrices: `reports/confusion_matrix_efficientnet_b0.png`, `reports/confusion_matrix_efficientnet_b2.png`
- Reliability Diagrams: `reports/calibration_efficientnet_b0.png`, `reports/calibration_efficientnet_b2.png`
- Dataset Class Distribution: `reports/class_distribution.png`

### Frequently Confused Species Pairs (`EfficientNet-B2` Test Split)
- `Black-tailed Godwit` → `Ruff` (2) — morphologically similar migratory waders.
- `Common Teal` → `Northern Shoveler` (2) — sympatric wetland dabbling ducks.
- `House Sparrow` → `Jungle Babbler` (2) — small brown passerines under-represented at ~25 train images/class.
- `Indian Robin` → `Jungle Babbler` (2), `Purple Sunbird` → `Yellow Wagtail` (2), `Spotted Dove` → `Asian Koel` (2).

## 8. Limitations & Future Enhancements
- **Limitations:** ~25 training images/species limits accuracy on cryptic/dimorphic passerines (e.g., `House Sparrow`); closed-world 33-class scope; CPU inference latency; image upload counts do not measure true wild ecosystem population density.
- **Future Enhancements:** Expand open-license dataset to 150–300 images/species (including female/juvenile plumages); train on GPU with MixUp/CutMix and focal/hierarchical taxonomic loss; add multi-modal bioacoustic call recognition; integrate PostgreSQL and GPS transect survey logging.

## 9. References
1. Tan, M., & Le, Q. (2019). *EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks*. ICML.
2. Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). *On Calibration of Modern Neural Networks*. ICML.
3. Liu, W., et al. / Howard, A., et al. *SSDLite320 MobileNetV3-Large* (Torchvision COCO Detection).
4. Ali, S. *The Book of Indian Birds*. Bombay Natural History Society (BNHS).
5. eBird India & State of India's Birds (2023); IUCN Red List of Threatened Species; iNaturalist Research-Grade Open-License Observations.
