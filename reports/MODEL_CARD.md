# Model Card — WingWatch AI (Global Bird Species Classifier)

## 1. Model Details
- **Model Name:** `WingWatch AI` Hybrid Global + Indian Avian Recognition Pipeline
- **Stage 1 Detector:** Torchvision `ssdlite320_mobilenet_v3_large` (COCO-pretrained, 91 categories)
- **Stage 2A Indian Specialist:** Fine-tuned `EfficientNet-B2` (`260×260` RGB input, 33 Indian bird species, `T = 0.7039`)
- **Stage 2B Global Recognizer:** Imageomics **BioCLIP** (`hf-hub:imageomics/bioclip`, ViT-B/16) zero-shot matcher across **2,502 global bird species** (`models/bioclip_global_index.pt`)
- **Abstention Threshold:** `0.50` (Validation sweep on Indian split achieving `85.83%` selective accuracy) + Normalized Entropy guard (`> 0.85`)
- **Artifact Paths:** `models/efficientnet_b2_indian_birds.pth`, `models/bioclip_global_index.pt`, `models/best_model_meta.json`, `data/global_birds_catalog.json`

## 2. Intended Use
- Educational, environmental informatics, and biodiversity demonstration tool for identifying 33 supported Indian resident and migratory bird species from clear photographs.
- **Out-of-Scope / Non-Intended Uses:** Automated wildlife census replacement without transect sampling; legal/regulatory wildlife enforcement; medical or ecological policy decisions without expert ornithological review.

## 3. Supported Bird Species (33 Indian Taxa)
Amur Falcon, Asian Koel, Bar-headed Goose, Black Drongo, Black-tailed Godwit, Bluethroat, Brahminy Kite, Cattle Egret, Common Myna, Common Teal, Coppersmith Barbet, Demoiselle Crane, Greater Coucal, Greater Flamingo, House Sparrow, Indian Grey Hornbill, Indian Peafowl, Indian Robin, Indian Roller, Jungle Babbler, Northern Shoveler, Osprey, Peregrine Falcon, Purple Sunbird, Red-vented Bulbul, Rose-ringed Parakeet, Rosy Starling, Ruff, Shikra, Siberian Stonechat, Spotted Dove, White-throated Kingfisher, Yellow Wagtail.

## 4. Dataset Sources & Splitting Procedure
- **Source:** iNaturalist Research-Grade observations filtered strictly for open licenses (`CC0`, `CC-BY`, `CC-BY-SA`). Full per-image attribution and licenses are stored in `data/dataset_manifest.csv`.
- **Size:** `1,192` clean images (`34–45` images/species; mean `36.1`).
- **Deduplication:** Removed `3` perceptual near-duplicates (`dHash` Hamming distance `<= 3`) and verified `0` corrupted or low-resolution (`<150px`) images.
- **Leakage-Free Split:** `846` Train (70%) / `173` Validation (15%) / `173` Held-Out Test (15%), grouped by photographer (`user_id`) and `observation_id` with `0` cross-split SHA-256 overlaps.

## 5. Evaluation Results
### A. Indian Held-Out Test Set (33 Species, N = 173)
| Architecture | Val Top-1 | Val Macro F1 | Test Top-1 | Test Top-3 | Test Top-5 | Test Macro F1 | Test ECE (Before → After) | Test Selective Acc @ 0.50 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `efficientnet_b0` (224px) | 66.47% | 0.6680 | 63.01% | 81.50% | 86.71% | 0.6141 | 0.1084 → 0.0751 | 78.70% (62.4% cov) |
| `efficientnet_b2` (260px) | **73.99%** | **0.7472** | **63.58%** | **84.39%** | **90.75%** | **0.6276** | 0.1148 → **0.0547** | **81.42%** (65.3% cov) |
| `BioCLIP` (2,502-way zero-shot) | 40.46% | — | 46.24% | 61.27% | 66.47% | — | 0.1040 | — |

### B. Independent Global Bird Test Set (20 Worldwide Species, N = 120)
- **BioCLIP (2,502-way zero-shot):** **Top-1 = 67.50%**, **Top-3 = 75.83%**, **Top-5 = 77.50%**, **Test ECE = 0.0554** (`reports/eval_global_bioclip.json`, `reports/calibration_bioclip_global.png`).
- **Hybrid Router (`EfficientNet-B2` + `BioCLIP`):** Achieves **65.83% Top-1 / 75.00% Top-3** on the 20-species Global Test Set while retaining Indian-specialist coverage.

## 6. Confidence Interpretation & Calibration
- Raw softmax probabilities are **not** equivalent to field accuracy. After temperature scaling (`T = 0.7039`), Held-Out Test Expected Calibration Error (ECE) dropped from `0.1148` to `0.0547`, and mean confidence on correct test predictions (`77.4%`) clearly separates from incorrect predictions (`46.1%`).
- Predictions below `50%` calibrated probability or above `0.85` normalized entropy abstain with: `"Unable to confidently identify this bird. Please upload a clearer image."`

## 7. Known Limitations & Potential Failure Cases
1. **Small Dataset Scale (~25 train images/species):** Limits fine-grained generalization on cryptic/sexually dimorphic small brown passerines (e.g., `House Sparrow` test F1 = `0.2222`, `Jungle Babbler` = `0.3333`).
2. **Visually Similar Taxa:** Wetland ducks (`Common Teal` vs `Northern Shoveler`), waders (`Black-tailed Godwit` vs `Ruff`), and small chats (`Siberian Stonechat` vs `Bluethroat`) remain primary confusion pairs.
3. **Closed-World Species Set:** Only 33 of India's 1,350+ bird species are supported. Unfamiliar Indian or exotic species (e.g., Macaws, Common Kingfisher) should abstain, though a visually similar unsupported taxon can occasionally score above threshold.
4. **Environmental Conditions:** Severe motion blur, backlighting, distant silhouettes, or dense foliage occlusion degrade Stage 1 detection and Stage 2 classification.
