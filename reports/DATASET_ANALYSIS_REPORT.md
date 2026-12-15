# Phase 2: Curated Indian Bird Dataset Analysis Report

**Source:** iNaturalist Research-Grade Open-Licensed Observations (`cc0`, `cc-by`, `cc-by-sa`)  
**Manifest File:** `data\dataset_manifest.csv` (includes per-image `observation_id`, `user_id`, `license_code`, and `attribution`)  
**Distribution Chart:** `reports\class_distribution.png`

---

## 1. Dataset Summary & Integrity Audit
- **Total Clean Images:** 1192
- **Total Species:** 33 / 33 supported Indian species
- **Missing Classes:** 0 (None)
- **Images per Species:** min = 34, max = 45, mean = 36.1
- **Corrupted / Unreadable Images Removed:** 0
- **Low-Resolution (<150px) Images Removed:** 0
- **Exact SHA-256 Duplicates Removed:** 0
- **Near-Duplicates (dHash Hamming <= 3) Removed:** 3
- **Stage 1 COCO Bird-Box Cropped Images:** 853 (71.6%)
- **Image Dimensions Range:** 236–500 px (width) × 169–500 px (height)

## 2. Leakage-Free Group Split Summary
- **Train Split:** 846 images
- **Validation Split:** 173 images
- **Held-Out Test Split:** 173 images
- **Cross-Split SHA-256 Overlap:** Train∩Val = 0, Train∩Test = 0, Val∩Test = 0
- **Observer Grouping:** All photos from a given iNaturalist `user_id` and `observation_id` are assigned exclusively to a single split.

## 3. Per-Species Split Counts
| Species | Scientific Name | Total | Train (70%) | Val (15%) | Test (15%) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| Amur Falcon | *Falco amurensis* | 45 | 31 | 7 | 7 |
| Asian Koel | *Eudynamys scolopaceus* | 45 | 31 | 7 | 7 |
| Bar-headed Goose | *Anser indicus* | 45 | 31 | 7 | 7 |
| Black Drongo | *Dicrurus macrocercus* | 45 | 31 | 7 | 7 |
| Black-tailed Godwit | *Limosa limosa* | 35 | 25 | 5 | 5 |
| Bluethroat | *Luscinia svecica* | 35 | 25 | 5 | 5 |
| Brahminy Kite | *Haliastur indus* | 34 | 24 | 5 | 5 |
| Cattle Egret | *Bubulcus ibis* | 35 | 25 | 5 | 5 |
| Common Myna | *Acridotheres tristis* | 35 | 25 | 5 | 5 |
| Common Teal | *Anas crecca* | 35 | 25 | 5 | 5 |
| Coppersmith Barbet | *Psilopogon haemacephalus* | 34 | 24 | 5 | 5 |
| Demoiselle Crane | *Grus virgo* | 35 | 25 | 5 | 5 |
| Greater Coucal | *Centropus sinensis* | 35 | 25 | 5 | 5 |
| Greater Flamingo | *Phoenicopterus roseus* | 35 | 25 | 5 | 5 |
| House Sparrow | *Passer domesticus* | 35 | 25 | 5 | 5 |
| Indian Grey Hornbill | *Ocyceros birostris* | 35 | 25 | 5 | 5 |
| Indian Peafowl | *Pavo cristatus* | 35 | 25 | 5 | 5 |
| Indian Robin | *Copsychus fulicatus* | 35 | 25 | 5 | 5 |
| Indian Roller | *Coracias benghalensis* | 35 | 25 | 5 | 5 |
| Jungle Babbler | *Argya striata* | 35 | 25 | 5 | 5 |
| Northern Shoveler | *Spatula clypeata* | 35 | 25 | 5 | 5 |
| Osprey | *Pandion haliaetus* | 35 | 25 | 5 | 5 |
| Peregrine Falcon | *Falco peregrinus* | 35 | 25 | 5 | 5 |
| Purple Sunbird | *Cinnyris asiaticus* | 35 | 25 | 5 | 5 |
| Red-vented Bulbul | *Pycnonotus cafer* | 35 | 25 | 5 | 5 |
| Rose-ringed Parakeet | *Psittacula krameri* | 35 | 25 | 5 | 5 |
| Rosy Starling | *Pastor roseus* | 35 | 25 | 5 | 5 |
| Ruff | *Calidris pugnax* | 35 | 25 | 5 | 5 |
| Shikra | *Accipiter badius* | 35 | 25 | 5 | 5 |
| Siberian Stonechat | *Saxicola maurus* | 35 | 25 | 5 | 5 |
| Spotted Dove | *Spilopelia chinensis* | 35 | 25 | 5 | 5 |
| White-throated Kingfisher | *Halcyon smyrnensis* | 35 | 25 | 5 | 5 |
| Yellow Wagtail | *Motacilla flava* | 34 | 24 | 5 | 5 |
