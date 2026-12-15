"""
About Project Page
==================
Academic documentation covering problem statement, objectives, methodology,
model architecture, technology stack, workflow diagram, and UN SDG 15.
"""

import os

import streamlit as st

from ui_styles import STUDIO_SUBTITLE, STUDIO_TITLE, load_local_image, render_page_banner


def render_about_page() -> None:
    """Render the About Project page for a college AI/ML & Environmental Science project."""
    render_page_banner(
        pill="B.E. Computer Science & Engineering (AI & ML)",
        title=STUDIO_TITLE,
        subtitle=STUDIO_SUBTITLE,
    )

    tab_overview, tab_arch, tab_sdg = st.tabs([
        "Problem, Objectives & Methodology",
        "Architecture, Tech Stack & Workflow",
        "UN SDG 15: Life on Land",
    ])

    with tab_overview:
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            st.markdown(
                '<div class="studio-card">'
                '<h4 style="color:#133E2B;margin-top:0;">Problem Statement</h4>'
                '<p style="color:#14281D;font-size:0.92rem;line-height:1.6;">'
                'India hosts over 1,350 resident and migratory bird species, making avian communities sensitive '
                'bio-indicators of forest and wetland health. Manual field surveys require specialist taxonomic '
                'expertise, are slow to scale across large habitats, and suffer from inconsistent record keeping.'
                '</p>'
                '<h4 style="color:#133E2B;">Project Objectives</h4>'
                '<ul style="color:#14281D;font-size:0.9rem;line-height:1.65;margin-bottom:0;">'
                '<li>Automate fine-grained recognition of Indian resident and Central Asian Flyway migratory birds.</li>'
                '<li>Prevent false positives on non-bird photographs via Stage 1 object detection.</li>'
                '<li>Flag low-confidence or out-of-distribution (OOD) birds honestly using probability &amp; entropy cutoffs.</li>'
                '<li>Compute ecological biodiversity indices (Richness S, Shannon H\', Simpson 1-D) from verified detections.</li>'
                '</ul>'
                '</div>',
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                '<div class="studio-card">'
                '<h4 style="color:#133E2B;margin-top:0;">Methodology</h4>'
                '<ol style="color:#14281D;font-size:0.9rem;line-height:1.7;margin-bottom:10px;">'
                '<li><b>Image Validation &amp; Deduplication:</b> Uploaded JPG/PNG files are verified in memory and hashed with SHA-256 to prevent duplicate processing.</li>'
                '<li><b>Stage 1 Avian Verification:</b> Pretrained COCO SSDLite320 MobileNetV3 detects birds, rejects non-bird subjects, and extracts bird bounding boxes.</li>'
                '<li><b>Stage 2 Species Classification:</b> Fine-grained avian classifier predicts top candidate taxa on 224&times;224 normalized crops.</li>'
                '<li><b>Uncertainty &amp; OOD Guard:</b> Predictions below the user threshold or with Normalized Shannon Entropy &gt; 0.88 are flagged as uncertain.</li>'
                '<li><b>Persistence &amp; Ecological Analysis:</b> Results are logged in local SQLite for biodiversity computation and PDF/CSV/HTML reporting.</li>'
                '</ol>'
                '</div>',
                unsafe_allow_html=True,
            )

    with tab_arch:
        st.markdown("#### End-to-End Processing Workflow")
        st.markdown(
            '<div class="studio-card">'
            '<div class="wf-grid">'
            '<div class="wf-node"><div class="wf-step-tag">Step 1</div><b>Image Upload</b><p style="font-size:0.78rem;color:#4A6356;margin:4px 0 0 0;">JPG/PNG validation &amp; SHA-256 dedup</p></div>'
            '<div class="wf-node"><div class="wf-step-tag">Step 2</div><b>Stage 1 Detector</b><p style="font-size:0.78rem;color:#4A6356;margin:4px 0 0 0;">COCO SSDLite320 bird localization &amp; crop</p></div>'
            '<div class="wf-node"><div class="wf-step-tag">Step 3</div><b>Stage 2 Classifier</b><p style="font-size:0.78rem;color:#4A6356;margin:4px 0 0 0;">Fine-grained avian species probabilities</p></div>'
            '<div class="wf-node"><div class="wf-step-tag">Step 4</div><b>OOD Guard</b><p style="font-size:0.78rem;color:#4A6356;margin:4px 0 0 0;">Confidence threshold &amp; entropy check</p></div>'
            '<div class="wf-node"><div class="wf-step-tag">Step 5</div><b>SQLite &amp; Indices</b><p style="font-size:0.78rem;color:#4A6356;margin:4px 0 0 0;">History, Shannon/Simpson &amp; PDF export</p></div>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )

        m1, m2 = st.columns(2, gap="medium")
        with m1:
            st.markdown(
                '<div class="studio-card">'
                '<h4 style="color:#133E2B;margin-top:0;">Model Architecture</h4>'
                '<ul style="color:#14281D;font-size:0.9rem;line-height:1.65;margin-bottom:0;">'
                '<li><b>Stage 1 Detector:</b> Torchvision <code>ssdlite320_mobilenet_v3_large</code> pretrained on COCO (91 categories) for bird vs. non-bird separation and multi-bird bounding boxes.</li>'
                '<li><b>Stage 2 Classifier:</b> EfficientNet-B0 transfer-learning architecture / pretrained 525-species avian model with 224&times;224 ImageNet normalization.</li>'
                '<li><b>Decoupled Registry:</b> Visual species labels map to authoritative Indian ornithological metadata (Salim Ali / BNHS, eBird India, IUCN Red List).</li>'
                '</ul>'
                '</div>',
                unsafe_allow_html=True,
            )
        with m2:
            st.markdown("#### Technology Stack")
            st.markdown(
                """
| Layer | Technology |
| :--- | :--- |
| **Language** | Python 3.10+ |
| **Web Application** | Streamlit |
| **Deep Learning** | PyTorch, Torchvision, Transformers / Safetensors |
| **Analytics & Charts** | Pandas, NumPy, Plotly |
| **Storage** | SQLite (`data/analysis_history.db`) |
| **PDF Reports** | ReportLab |
"""
            )

    with tab_sdg:
        s_col1, s_col2 = st.columns([1, 2.4], gap="medium")
        with s_col1:
            sdg_img = load_local_image(os.path.join("assets", "sdg15.png"))
            if sdg_img is not None:
                st.image(sdg_img, width="stretch")
            else:
                st.markdown(
                    '<div class="studio-banner" style="text-align:center;"><h1>15</h1><p>LIFE ON LAND</p></div>',
                    unsafe_allow_html=True,
                )
        with s_col2:
            st.markdown(
                '<div class="studio-card">'
                '<h4 style="color:#133E2B;margin-top:0;">UN Sustainable Development Goal 15: Life on Land</h4>'
                '<p style="color:#4A6356;font-style:italic;line-height:1.6;">'
                '"Protect, restore and promote sustainable use of terrestrial ecosystems, sustainably manage forests, '
                'combat desertification, and halt and reverse land degradation and halt biodiversity loss."'
                '</p>'
                '<ul style="color:#14281D;font-size:0.9rem;line-height:1.7;margin-bottom:0;">'
                '<li><b>Target 15.1:</b> Supports monitoring of freshwater wetlands and terrestrial forest habitats using resident and migratory waterbird indicators.</li>'
                '<li><b>Target 15.5:</b> Tracks quantitative richness and diversity trends to surface early signs of habitat degradation.</li>'
                '<li><b>Target 15.9:</b> Translates photographic field logs into structured CSV/PDF reports for environmental assessment.</li>'
                '</ul>'
                '</div>',
                unsafe_allow_html=True,
            )
