"""
UI Theme, CSS Design System, and Visual Rendering Helpers
========================================================
Palette:
- Dark Forest Green (#133E2B, #1B4332, #2D6A4F)
- Sage Green (#40916C, #52B788, #74C69D)
- Cream & White (#FCFBF7, #F6F3ED, #FFFFFF)
- Mint Green Accents (#95D5B2, #D8F3DC)
"""

import html
import os
from typing import Any, Dict, List, Optional

from PIL import Image, ImageDraw, ImageOps
import streamlit as st


STUDIO_TITLE = "WingWatch AI"
STUDIO_SUBTITLE = "Global Bird Recognition & Biodiversity Platform"


STUDIO_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --forest-950: #0C261B;
    --forest-900: #133E2B;
    --forest-800: #1B4332;
    --forest-700: #2D6A4F;
    --sage-600: #40916C;
    --sage-500: #52B788;
    --sage-400: #74C69D;
    --mint-300: #95D5B2;
    --mint-200: #B7E4C7;
    --mint-100: #D8F3DC;
    --mint-50:  #EFF8F2;
    --cream-50: #FCFBF7;
    --cream-100: #F6F3ED;
    --cream-200: #EAE4D7;
    --white: #FFFFFF;
    --text-dark: #14281D;
    --text-muted: #4A6356;
    --border-soft: #DCE8E0;
    --shadow-card: 0 6px 20px -6px rgba(19, 62, 43, 0.08), 0 2px 6px -2px rgba(19, 62, 43, 0.04);
}

/* Safe typography: never override Material Symbols icon fonts */
html, body, .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    background-color: var(--cream-50);
    color: var(--text-dark);
    overflow-x: hidden;
}

.stMarkdown p, .stMarkdown li, .stMarkdown td, .stMarkdown th, label, input, textarea {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}

[data-testid="stIconMaterial"],
[class*="material-symbols"],
.material-symbols-rounded,
.material-symbols-outlined,
.material-icons {
    font-family: 'Material Symbols Rounded', 'Material Symbols Outlined', 'Material Icons' !important;
    font-feature-settings: 'liga' !important;
    -webkit-font-feature-settings: 'liga' !important;
}

.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1320px;
}

/* Sidebar Styling */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #133E2B 0%, #1B4332 100%);
    border-right: 1px solid rgba(183, 228, 199, 0.2);
}

[data-testid="stSidebar"] * {
    color: #F4F9F5;
}

[data-testid="stSidebar"] .stRadio label p {
    color: #ECF6EF !important;
    font-weight: 600 !important;
    font-size: 0.94rem !important;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] code {
    background: rgba(216, 243, 220, 0.16);
    color: #B7E4C7;
}

.sidebar-brand {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(183, 228, 199, 0.22);
    border-radius: 14px;
    padding: 14px 14px 12px 14px;
    margin-bottom: 14px;
    text-align: center;
}

.sidebar-brand-title {
    font-family: 'Fraunces', serif;
    font-size: 1.18rem;
    font-weight: 700;
    color: #FFFFFF;
    margin: 6px 0 2px 0;
    line-height: 1.2;
}

.sidebar-brand-sub {
    font-size: 0.72rem;
    color: #B7E4C7;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}

.sidebar-stat-box {
    background: rgba(12, 38, 27, 0.55);
    border: 1px solid rgba(183, 228, 199, 0.22);
    border-radius: 10px;
    padding: 10px 12px;
    font-size: 0.8rem;
    line-height: 1.6;
}

/* Page Banner */
.studio-banner {
    background: linear-gradient(135deg, var(--forest-900) 0%, var(--forest-800) 58%, var(--forest-700) 100%);
    border-radius: 16px;
    padding: 24px 28px;
    color: var(--white);
    margin-bottom: 20px;
    box-shadow: var(--shadow-card);
    border: 1px solid rgba(183, 228, 199, 0.25);
}

.studio-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(216, 243, 220, 0.18);
    border: 1px solid rgba(216, 243, 220, 0.35);
    color: #D8F3DC;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    margin-bottom: 10px;
}

.studio-banner h1, .studio-banner h2 {
    font-family: 'Fraunces', serif;
    color: #FFFFFF !important;
    margin: 0 0 6px 0;
    font-size: 1.85rem;
    line-height: 1.2;
}

.studio-banner p {
    color: #D8F3DC;
    margin: 0;
    font-size: 0.95rem;
    line-height: 1.55;
    max-width: 780px;
}

/* Cards & KPIs */
.studio-card {
    background: var(--white);
    border: 1px solid var(--border-soft);
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 16px;
    box-shadow: var(--shadow-card);
}

.studio-card-cream {
    background: var(--cream-100);
    border: 1px solid var(--cream-200);
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 16px;
}

.kpi-card {
    background: var(--white);
    border: 1px solid var(--border-soft);
    border-top: 4px solid var(--sage-600);
    border-radius: 14px;
    padding: 16px 18px;
    box-shadow: var(--shadow-card);
    margin-bottom: 12px;
}

.kpi-card.forest { border-top-color: var(--forest-800); }
.kpi-card.mint { border-top-color: var(--sage-400); }
.kpi-card.amber { border-top-color: #B7791F; }

.kpi-label {
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-muted);
    margin-bottom: 6px;
}

.kpi-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.75rem;
    font-weight: 600;
    color: var(--forest-900);
    line-height: 1.15;
    margin-bottom: 4px;
    word-break: break-word;
}

.kpi-sub {
    font-size: 0.78rem;
    color: var(--forest-700);
    font-weight: 600;
}

/* Badges */
.badge-pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 11px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 700;
    line-height: 1.3;
}

.badge-verified {
    background: #DCFCE7;
    color: #166534;
    border: 1px solid #86EFAC;
}

.badge-migrant {
    background: #E0F2FE;
    color: #075985;
    border: 1px solid #BAE6FD;
}

.badge-uncertain {
    background: #FEF3C7;
    color: #92400E;
    border: 1px solid #FDE68A;
}

.badge-rejected {
    background: #FEE2E2;
    color: #991B1B;
    border: 1px solid #FECACA;
}

.badge-mint {
    background: var(--mint-100);
    color: var(--forest-900);
    border: 1px solid var(--mint-300);
}

/* Prediction Outcome Panels */
.panel-success {
    background: linear-gradient(135deg, #F3FBF6 0%, #FFFFFF 100%);
    border: 1.5px solid #86EFAC;
    border-left: 5px solid var(--forest-700);
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 14px;
}

.panel-warning {
    background: linear-gradient(135deg, #FFFBEB 0%, #FFFFFF 100%);
    border: 1.5px solid #FCD34D;
    border-left: 5px solid #D97706;
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 14px;
}

.panel-danger {
    background: linear-gradient(135deg, #FEF2F2 0%, #FFFFFF 100%);
    border: 1.5px solid #FCA5A5;
    border-left: 5px solid #DC2626;
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 14px;
}

.species-heading {
    font-family: 'Fraunces', serif;
    font-size: 1.55rem;
    font-weight: 700;
    color: var(--forest-950);
    margin: 8px 0 2px 0;
    line-height: 1.2;
}

.species-sci {
    font-style: italic;
    color: var(--forest-700);
    font-size: 0.96rem;
    margin-bottom: 12px;
}

.conf-bar-wrap {
    background: var(--cream-50);
    border: 1px solid var(--border-soft);
    border-radius: 10px;
    padding: 10px 12px;
    margin: 10px 0;
}

.conf-bar-track {
    background: #E2ECE6;
    border-radius: 999px;
    height: 9px;
    overflow: hidden;
}

.conf-bar-fill {
    background: linear-gradient(90deg, var(--sage-500) 0%, var(--forest-800) 100%);
    height: 100%;
    border-radius: 999px;
}

/* Metadata Grid */
.meta-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    gap: 10px;
    margin: 10px 0;
}

.meta-box {
    background: var(--cream-50);
    border: 1px solid var(--border-soft);
    border-radius: 10px;
    padding: 9px 12px;
}

.meta-box b {
    display: block;
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--forest-700);
    margin-bottom: 2px;
}

.meta-box span {
    font-size: 0.86rem;
    color: var(--text-dark);
    line-height: 1.45;
}

/* File Uploader Clean Frame */
[data-testid="stFileUploader"] {
    background: var(--white);
    border: 2px dashed var(--mint-300);
    border-radius: 14px;
    padding: 12px;
}

[data-testid="stFileUploader"]:hover {
    border-color: var(--forest-700);
    background: var(--mint-50);
}

/* Buttons */
div.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, var(--forest-900) 0%, var(--forest-700) 100%);
    color: #FFFFFF !important;
    border: none;
    border-radius: 10px;
    font-weight: 700;
    box-shadow: 0 4px 12px rgba(19, 62, 43, 0.22);
}

div.stButton > button[kind="secondary"], div.stDownloadButton > button {
    background: var(--white);
    color: var(--forest-900) !important;
    border: 1px solid var(--mint-300);
    border-radius: 10px;
    font-weight: 600;
}

div.stButton > button[kind="secondary"]:hover, div.stDownloadButton > button:hover {
    background: var(--mint-50);
    border-color: var(--forest-700);
}

/* Workflow Grid */
.wf-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 12px;
}

.wf-node {
    background: var(--cream-50);
    border: 1px solid var(--border-soft);
    border-top: 3px solid var(--sage-500);
    border-radius: 12px;
    padding: 14px 12px;
    text-align: center;
}

.wf-step-tag {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: var(--forest-700);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 4px;
}

/* Empty State */
.empty-state {
    background: var(--white);
    border: 1.5px dashed var(--mint-300);
    border-radius: 16px;
    padding: 42px 24px;
    text-align: center;
    margin: 12px 0;
}

.empty-state h3 {
    font-family: 'Fraunces', serif;
    color: var(--forest-900);
    margin: 8px 0 6px 0;
}

.empty-state p {
    color: var(--text-muted);
    max-width: 520px;
    margin: 0 auto;
    font-size: 0.93rem;
    line-height: 1.55;
}
</style>
"""


def inject_studio_css() -> None:
    """Inject the unified Forest & Sage theme CSS."""
    st.markdown(STUDIO_CSS, unsafe_allow_html=True)


def render_page_banner(pill: str, title: str, subtitle: str) -> None:
    """Render a consistent header banner for each application page."""
    st.markdown(
        f'<div class="studio-banner">'
        f'<div class="studio-pill">{html.escape(pill)}</div>'
        f'<h2>{html.escape(title)}</h2>'
        f'<p>{html.escape(subtitle)}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )


def load_local_image(rel_path: str) -> Optional[Image.Image]:
    """Load a local image safely with EXIF orientation correction."""
    try:
        if rel_path and os.path.exists(rel_path):
            with Image.open(rel_path) as img:
                return ImageOps.exif_transpose(img).copy()
    except Exception:
        pass
    return None


def draw_bird_bounding_boxes(
    image: Image.Image,
    detected_birds: List[Dict[str, Any]],
) -> Optional[Image.Image]:
    """Return a copy of the image with Stage 1 bird bounding boxes drawn, or None if no boxes."""
    boxes = [b for b in (detected_birds or []) if isinstance(b.get("box"), (list, tuple)) and len(b["box"]) == 4]
    if not boxes:
        return None

    annotated = image.convert("RGB").copy()
    draw = ImageDraw.Draw(annotated)
    stroke_w = max(3, int(round(min(annotated.size) * 0.006)))

    for idx, b in enumerate(boxes, start=1):
        x1, y1, x2, y2 = [float(c) for c in b["box"]]
        is_uncertain = bool(b.get("is_uncertain", False))
        color = "#D97706" if is_uncertain else "#10B981"
        draw.rectangle([x1, y1, x2, y2], outline=color, width=stroke_w)

        label_sp = "Uncertain Bird" if is_uncertain else b.get("top_species", f"Bird #{idx}")
        det_pct = b.get("detection_percent", "")
        tag = f"#{idx} {label_sp} ({det_pct})" if det_pct else f"#{idx} {label_sp}"

        text_y = max(0.0, y1 - 22.0)
        text_w = min(annotated.width - x1, max(110.0, len(tag) * 7.2 + 12.0))
        draw.rectangle([x1, text_y, x1 + text_w, text_y + 20.0], fill=color)
        draw.text((x1 + 5.0, text_y + 4.0), tag, fill="#FFFFFF")

    return annotated
