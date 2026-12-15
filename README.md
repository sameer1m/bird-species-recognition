# Deep Learning-Based Bird Species Recognition & Biodiversity Estimation

A College Environmental Science and Artificial Intelligence & Machine Learning Project  
**Author:** B.E. Computer Science & Engineering (AI & ML)  
**Sustainable Development Goal:** UN SDG 15 — Life on Land  

---

## 1. Project Overview

Birds are vital bio-indicators of environmental health, forest vitality, and wetland stability. India is home to over **1,350 bird species**, including both resident breeders and seasonal visitors travelling thousands of kilometres along the **Central Asian Flyway** (e.g. Bar-headed Geese, Greater Flamingos, Demoiselle Cranes).

Traditional bird surveys require specialist taxonomic expertise and are difficult to scale across vast sanctuaries. This project implements a complete, working, beginner-friendly system that combines:
1. **Fine-Grained Deep Learning:** Fine-tuning an **EfficientNet-B0** convolutional neural network to recognize Indian bird species from photographs.
2. **Decoupled Ornithological Registry:** Connecting visual identification with an authoritative Indian ornithological database (eBird India, Salim Ali / BNHS) to look up ecological and migration status.
3. **Honest Uncertainty & Out-of-Distribution (OOD) Handling:** Explicitly flagging unfamiliar, low-confidence, or out-of-distribution birds as `"Unknown or unsupported species — further verification required."`
4. **Ecological Biodiversity Dashboard:** Automatically calculating mathematical biodiversity metrics from accepted observations:
   - **Species Richness ($S$)**
   - **Relative Abundance ($p_i$)**
   - **Shannon Diversity Index ($H'$)** and Pielou's Evenness ($J'$)
   - **Simpson Dominance Index ($D$)** and **Gini-Simpson Diversity ($1 - D$)**

---

## 2. Technology Stack

- **Programming Language:** Python 3.10+
- **Web Interface:** Streamlit (clean, nature-inspired green design)
- **Deep Learning Framework:** PyTorch & torchvision
- **Primary Model Architecture:** EfficientNet-B0 (Transfer Learning)
- **Alternative Benchmark Models:** MobileNetV2 and ResNet50
- **Data Processing:** NumPy, Pandas, Pillow (PIL)
- **Visualizations:** Plotly & Matplotlib
- **Metrics & Validation:** Scikit-learn & Python `unittest`

---

## 3. Project Structure & Codebase Explanation

| File / Folder | Purpose in Simple English |
| :--- | :--- |
| **`app.py`** | The main Streamlit web application. Contains four pages: **Home**, **Bird Recognition**, **Biodiversity Dashboard**, and **About Project**. |
| **`model.py`** | PyTorch deep learning module. Defines the EfficientNet-B0 transfer learning architecture, preprocessing pipeline (224×224), checkpoint loading, Top-5 prediction, and entropy-based uncertainty detection. |
| **`biodiversity.py`** | Ecological calculation engine. Implements mathematical formulas for Species Richness, Relative Abundance, Shannon Index, and Simpson Indices ($D$ and $1 - D$). |
| **`species_data.py`** | Authoritative ornithological reference database of Indian bird species (Resident vs. Migratory, IUCN status, habitat, diet, and BNHS/eBird citations). |
| **`train.py`** | PyTorch training pipeline. Implements 70% Train / 15% Val / 15% Test stratified splitting, data augmentation, two-phase transfer learning (head training then fine-tuning), and confusion matrix export. |
| **`evaluate.py`** | Standalone evaluation script to test a saved `.pth` checkpoint on an unseen test dataset. |
| **`setup_sample_data.py`** | Helper script to create test card images for Peafowl, Goose, Sparrow, and abstract noise for testing without needing live camera photos. |
| **`requirements.txt`** | List of required Python packages. |
| **`tests/test_biodiversity.py`** | Unit tests validating the mathematical accuracy of all biodiversity formulas. |

---

## 4. Windows Setup Guide (Step-by-Step)

### Prerequisites: Python Installation
If Python is not yet installed on your Windows laptop:
1. Open PowerShell and run:
   ```powershell
   winget install Python.Python.3.11 --silent --accept-package-agreements --accept-source-agreements
   ```
   *Or download the official installer directly from [python.org](https://www.python.org/downloads/) (ensure you tick **"Add Python to PATH"** during installation).*
2. Restart your PowerShell terminal after installation to refresh your system PATH.

### Step 1: Open PowerShell in the Project Directory
Navigate to the project folder:
```powershell
cd c:\Users\sameermulla\OneDrive\Desktop\BirdSpeciesRecognition
```

### Step 2: Create a Python Virtual Environment
Creating a virtual environment keeps project dependencies isolated from the rest of your system:
```powershell
python -m venv venv
```

### Step 3: Activate the Virtual Environment
Activate the environment in PowerShell:
```powershell
.\venv\Scripts\Activate.ps1
```
*(If PowerShell displays an execution policy error, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and then run the activation command again).*

### Step 4: Install Required Dependencies
Install the required packages using pip:
```powershell
pip install -r requirements.txt
```

> **Note on Internet Connection:**  
> An internet connection is required **only during package installation** and when PyTorch downloads the initial standard ImageNet pretrained backbone weights on the first run. After that, the application runs **100% offline on local CPU**.

---

## 5. How to Run the Web Application

With your virtual environment activated:
```powershell
streamlit run app.py
```
Streamlit will launch local server at:
👉 **`http://localhost:8501`**

---

## 6. Website Pages & Workflow

### 1. Home Page
- Project introduction, significance of Indian avifauna, and project objectives.
- Interactive workflow flowchart showing the end-to-end computer vision and biodiversity pipeline.
- Summary of the supported Indian resident and migratory species registry.

### 2. Bird Recognition Page
- **Upload:** Upload one or multiple bird photographs (JPG, JPEG, PNG).
- **Inference:** Runs the photograph through EfficientNet-B0 to extract features and predict top candidate classes.
- **Top-5 Predictions:** Displays probabilities and top candidates in an interactive horizontal bar chart.
- **Confidence Threshold Slider:** Users can adjust the sensitivity (e.g. 55%).
- **Uncertainty Flag:** If the maximum confidence is below the threshold or prediction entropy is high, the app displays:  
  **`"Unknown or unsupported species — further verification required."`**
- **Ecological Metadata Card:** For verified predictions, queries `species_data.py` to display the species' known status in India (Resident vs. Migratory), IUCN status, habitat, diet, and reference citations.
- **Action Buttons:**
  - *Accept Observation:* Adds the record to the session's biodiversity records.
  - *Contribute to Dataset:* Archives verified field photographs locally for future model retraining.

### 3. Biodiversity Dashboard Page
- **Metrics Cards:** Total observations ($N$), Species Richness ($S$), Shannon Index ($H'$), Simpson Dominance ($D$), and Gini-Simpson Index ($1 - D$).
- **One-Click Demo:** Click **"Load Sample Survey Data"** to immediately demonstrate the dashboard with 166 realistic observations from an Indian wetland/woodland site.
- **Interactive Charts:** Plotly bar chart of species counts and donut chart of relative species composition ($p_i$).
- **Data Export:** Download observation summaries directly as CSV.
- **Environmental Science Caveat:** Explicitly warns that results describe the uploaded sample, not the true geographic census, and highlights photographic bias (multiple photos of the same bird).

### 4. About Project Page
- Detailed problem statement on avian decline and monitoring challenges.
- Deep learning methodology: compound scaling of EfficientNet-B0, two-phase transfer learning protocol.
- Target applications across five domains.
- **UN Sustainable Development Goal 15 (Life on Land)** in-depth alignment.
- Honest limitations (camera noise, lighting, out-of-distribution scope).

---

## 7. Model Training & Evaluation Pipeline (`train.py`)

When you obtain or collect a labelled Indian bird dataset:

1. Organize images into class folders:
   ```
   data/indian_birds/
       ├── Indian Peafowl/
       ├── House Sparrow/
       ├── Bar-headed Goose/
       └── ...
   ```
2. Run the two-phase training pipeline:
   ```powershell
   python train.py --data_dir ./data/indian_birds --epochs_head 5 --epochs_fine_tune 10 --batch_size 16 --model efficientnet_b0
   ```
3. What `train.py` executes:
   - **70% / 15% / 15% Stratified Split:** Splits images before augmentation to eliminate data leakage.
   - **Data Augmentation:** Random Resized Crop, Horizontal Flip, Rotation (15°), Color Jitter.
   - **Phase 1 (Linear Probe):** Freezes backbone, trains the custom Indian bird classification head.
   - **Phase 2 (Fine-Tuning):** Unfreezes all layers, fine-tunes with Cosine Annealing learning rate.
   - **Metrics:** Computes Top-1 Accuracy, Top-5 Accuracy, Precision, Recall, and F1-score on the unseen 15% test set.
   - **Serialization:** Saves weights to `models/efficientnet_b0_indian_birds.pth` and class list to `models/efficientnet_b0_indian_birds_species.json`.
   - **Confusion Matrix:** Generates `models/efficientnet_b0_confusion_matrix.png`.

### CUB-200-2011 Benchmarking Note:
To reproduce academic benchmark numbers referenced in the project presentation:
```powershell
python train.py --data_dir ./data/CUB_200_2011 --benchmark_cub
```
*Note: CUB-200-2011 contains North American bird species; it serves strictly as an academic baseline to compare against published literature.*

---

## 8. Mathematical Formulations (`biodiversity.py`)

$$\text{Species Richness } (S) = \sum_{i=1}^{M} [n_i > 0]$$

$$\text{Relative Abundance } (p_i) = \frac{n_i}{N}, \quad \text{where } N = \sum n_i$$

$$\text{Shannon Diversity Index } (H') = -\sum_{i=1}^{S} p_i \ln(p_i)$$

$$\text{Pielou's Evenness } (J') = \frac{H'}{\ln(S)} \quad (\text{for } S > 1)$$

$$\text{Simpson Dominance Index } (D) = \sum_{i=1}^{S} p_i^2$$

$$\text{Gini-Simpson Diversity Index } = 1 - D = 1 - \sum_{i=1}^{S} p_i^2$$

To verify the mathematical accuracy of these calculations, run the unit tests:
```powershell
python -m unittest tests/test_biodiversity.py
```

---

## 9. Alignment with UN Sustainable Development Goals

This project aligns exclusively with **UN Sustainable Development Goal 15: Life on Land**:
- **Target 15.1:** Conservation of terrestrial and inland freshwater ecosystems (monitoring wetland waterbirds and forest avifauna).
- **Target 15.5:** Halting biodiversity loss and preventing the extinction of threatened species through continuous, automated population tracking.
- **Target 15.9:** Integrating biodiversity values into national and local planning by providing quantitative diversity metrics ($H', D$).

---

## 10. Status of Project Features (Honest Academic Disclosure)

| Feature | Current Status | Notes |
| :--- | :--- | :--- |
| **Streamlit Web Application** | ✅ Completed & Tested | Runs smoothly on Windows with all 4 pages and custom nature UI. |
| **Transfer Learning Architecture** | ✅ Completed | EfficientNet-B0 with custom Indian classification head, Top-5 output, and OOD entropy estimation. |
| **Authoritative Reference Registry** | ✅ Completed | 33+ resident and migratory species mapped with authoritative citations (eBird, Salim Ali / BNHS). |
| **Biodiversity Calculation Engine** | ✅ Completed & Tested | Mathematically verified formulas for Richness, Abundance, Shannon, and Simpson ($D$ and $1-D$). |
| **Sample Data & Demo Engine** | ✅ Completed | One-click button to load 166 realistic field survey observations for classroom demonstrations. |
| **Training Pipeline (`train.py`)** | ✅ Completed | 70/15/15 split, augmentation, two-phase training, and metrics logging ready for any folder of labelled images. |
| **Fine-Tuned Custom Checkpoint** | ⏳ Ready for Data | Requires running `train.py` on your chosen Indian bird image folder. The web app operates with the pretrained backbone and initializes the custom head gracefully until fine-tuning is completed. |
