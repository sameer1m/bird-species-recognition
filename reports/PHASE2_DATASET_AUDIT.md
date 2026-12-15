# Phase 2: Dataset Quality Analysis & Acquisition Plan

**Project:** BIRD VISION AI  
**Audit Date:** 2026-12-09  

---

## 1. Existing Image Inventory Audit

| Folder | Total Files | Formats | Dimensions Range | Exact SHA-256 Duplicates | Corrupted Files |
| :--- | :---: | :--- | :--- | :--- | :---: |
| `data/indian_birds/` | **0** | None | N/A | N/A | N/A |
| `sample_images/` | **16** | JPEG (16) | 400×400 to 960×1440 | 0 inside folder; **5 exact duplicates of `assets/`** | 0 |
| `assets/` | **8** | JPEG (6), PNG (2) | 200×200 to 1200×1638 | Shared hashes with `sample_images/` | 0 |

### Detailed Findings in `sample_images/` (16 files)
- **Authentic Indian bird photographs (5):**
  1. `sample_indian_peafowl.jpg` (960×1440) — Indian Peafowl (*Pavo cristatus*)
  2. `sample_house_sparrow.jpg` (960×747) — House Sparrow (*Passer domesticus*)
  3. `sample_bar_headed_goose.jpg` (960×640) — Bar-headed Goose (*Anser indicus*)
  4. `test_shoveler.jpg` (960×640) — Northern Shoveler (*Spatula clypeata*)
  5. `test_crane.jpg` (960×1440) — Demoiselle Crane (*Grus virgo*)
- **Mislabeled bird photographs (2):**
  6. `sample_common_myna.jpg` (600×900) — **Actually a Blue-and-Gold Macaw**, not Common Myna.
  7. `sample_kingfisher.jpg` (960×960) — **Actually a Common Kingfisher (*Alcedo atthis*)**, not White-throated Kingfisher (*Halcyon smyrnensis*).
- **Synthetic / non-bird / negative test cases (9):**
  8. `test_person_and_bird.jpg` (800×400) — Side-by-side composite (`test_human.jpg` + `sample_house_sparrow.jpg`)
  9. `test_multiple_birds.jpg` (800×400) — Side-by-side composite (`sample_indian_peafowl.jpg` + `sample_house_sparrow.jpg`)
  10. `test_blurry_unclear.jpg` (960×747) — Blurred version of `sample_house_sparrow.jpg`
  11. `sample_unknown_noise.jpg` (400×400) — Synthetic placeholder card
  12. `test_human.jpg` (600×900) — Human portrait
  13. `test_dog.jpg` (960×638) — Dog
  14. `test_cat.jpg` (600×413) — Cat
  15. `test_cow.jpg` (960×643) — Cow
  16. `test_car.jpg` (960×720) — Car

### Critical Dataset Verdict
The existing repository has **zero training images** (`data/indian_birds/` does not exist). Training or validating an Indian bird classifier on 5–7 sample images is scientifically invalid.

---

## 2. Legitimate, Documented Dataset Sources Recommended

1. **iNaturalist Research-Grade Open-Licensed Observations (`api.inaturalist.org/v1/observations`)**
   - Filter strictly by `quality_grade=research` (community-verified species taxonomy) and **`photo_license=cc0,cc-by,cc-by-sa`**.
   - Every downloaded image records `observation_id`, `user_id` (photographer), `taxon_id`, `license_code`, and `attribution` in a provenance manifest (`data/dataset_manifest.csv`).
   - Enables **group-aware stratified splitting** by `observation_id` and `user_id` so photos from the same bird sighting or photographer never leak across Train, Validation, and Test sets.
2. **eBird / Macaulay Library (Cornell Lab of Ornithology)**
   - Authoritative Indian avifauna archive (`place=IN`); requires formal Cornell Lab academic/non-commercial data request and compliance with Macaulay Library Terms of Use.
3. **NABirds / CUB-200-2011 / Birds-525 (Academic Benchmarks)**
   - Useful for benchmarking transfer learning protocols, though North American taxa overlap only partially with Indian resident and Central Asian Flyway species.

---

## 3. Dataset Curation & Splitting Protocol to Implement
1. **Open-License Provenance Collection:** Curate a verified dataset of Indian bird species strictly from **CC0 / CC-BY / CC-BY-SA Research-Grade iNaturalist observations** (with full attribution & license metadata saved in `data/dataset_manifest.csv`).
2. **Quality & Integrity Checks:**
   - Verify image decoding (`PIL.Image.verify()`), RGB conversion, and minimum resolution (`>= 150px` min side).
   - Detect exact duplicates (SHA-256) and near-duplicates (64-bit perceptual difference hash `dHash`) and remove duplicates before splitting.
   - Run Stage 1 `BirdDetector` quality check / bird-box cropping audit and record bounding boxes & image sharpness statistics.
3. **Leakage-Free Stratified Group Split:**
   - Group by `(species, observation_id)` and `user_id` where possible, then perform stratified split into **70% Train / 15% Validation / 15% Test** (ensuring zero overlap of observations, SHA-256 hashes, or near-duplicate dHashes across splits).
4. **Imbalance & Realistic Augmentation:**
   - Training transforms: `RandomResizedCrop` (scale `0.75–1.0`), `RandomHorizontalFlip(p=0.5)`, mild `RandomRotation(12°)`, subtle `ColorJitter(brightness=0.15, contrast=0.15, saturation=0.12)`, and mild `RandomErasing(p=0.15, scale=(0.02, 0.10))` — avoiding hue distortion or extreme crops that destroy plumage/beak diagnostics.
   - Validation/Test transforms: Deterministic aspect-preserving resize (`256` / `Resize` + `CenterCrop` to target model size) matching inference preprocessing identically.
   - Class imbalance handled via inverse-frequency class weights in `CrossEntropyLoss` + optional `WeightedRandomSampler` (never duplicating validation/test samples).
