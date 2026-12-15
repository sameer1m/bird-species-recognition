"""
Bird Identification Page
========================
Complete 3-step workflow:
  Step 1: Upload (multi-image JPG/JPEG/PNG, preview, filename & size, remove, dedup)
  Step 2: Analyze (explicit Analyze Images button, progress bar, two-stage pipeline, SQLite save)
  Step 3: Results (original image, bounding-box view, verified species or honest rejection/OOD)
"""

import hashlib
import html
import io
import os
from typing import Any, Dict, List

from PIL import Image, ImageOps
import streamlit as st

try:
    import plotly.express as px
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

from history_store import classify_confidence_status, save_analysis_record
from species_data import get_complete_species_dossier, get_species_metadata
from ui_styles import draw_bird_bounding_boxes, render_page_banner


SAMPLE_TEST_OPTIONS = {
    "Indian Peafowl (Resident)": "sample_indian_peafowl.jpg",
    "House Sparrow (Resident)": "sample_house_sparrow.jpg",
    "White-throated Kingfisher (Resident)": "sample_kingfisher.jpg",
    "Northern Shoveler (Migrant)": "test_shoveler.jpg",
    "Demoiselle Crane (Migrant)": "test_crane.jpg",
    "Bar-headed Goose (Unsupported OOD)": "sample_bar_headed_goose.jpg",
    "Person + Bird (Isolation Test)": "test_person_and_bird.jpg",
    "Multiple Birds (Multi-Box)": "test_multiple_birds.jpg",
    "Human Portrait (Reject Non-Bird)": "test_human.jpg",
    "Blurry Image (Uncertain Bird)": "test_blurry_unclear.jpg",
}


def _format_file_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _build_short_description(species_name: str, ref_data: Dict[str, Any]) -> str:
    """Assemble a factual short species description from species_data.py without inventing facts."""
    dossier = get_complete_species_dossier(species_name)
    status = ref_data.get("status_in_india") or dossier.get("status_in_india", "")
    habitat = ref_data.get("habitat") or dossier.get("habitat", "")
    diet = ref_data.get("diet") or dossier.get("diet", "")
    plumage = dossier.get("plumage_and_dimorphism", "")
    parts = [p for p in [f"{status} in India." if status else "", plumage, f"Habitat: {habitat}" if habitat else "", f"Diet: {diet}" if diet else ""] if p]
    return " ".join(parts)


def _stage_image_bytes(
    raw_bytes: bytes,
    filename: str,
    staged: Dict[str, Dict[str, Any]],
    duplicate_names: List[str],
    invalid_names: List[str],
) -> None:
    """Validate and stage an uploaded image if its content hash is not already staged."""
    file_hash = hashlib.sha256(raw_bytes).hexdigest()
    if file_hash in staged:
        duplicate_names.append(filename)
        return

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img_probe:
            img_probe.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img_open:
            img_clean = ImageOps.exif_transpose(img_open).copy()
            width, height = img_clean.size
    except Exception:
        invalid_names.append(filename)
        return

    staged[file_hash] = {
        "hash": file_hash,
        "filename": filename,
        "bytes": raw_bytes,
        "size_bytes": len(raw_bytes),
        "size_label": _format_file_size(len(raw_bytes)),
        "dimensions": f"{width} × {height} px",
    }


def render_identify_page(classifier: Any, conf_threshold: float) -> None:
    """Render the 3-step Bird Identification workflow."""
    render_page_banner(
        pill="Two-Stage Vision Pipeline • Detector + Classifier",
        title="Bird Identification",
        subtitle="Upload photographs, run the Stage 1 COCO Bird Detector and Stage 2 Species Classifier, and review verified identifications or uncertainty rejections.",
    )

    # Initialize session state containers
    if "staged_uploads" not in st.session_state:
        st.session_state.staged_uploads = {}
    if "seen_widget_file_ids" not in st.session_state:
        st.session_state.seen_widget_file_ids = set()
    if "uploader_nonce" not in st.session_state:
        st.session_state.uploader_nonce = 0
    if "latest_analysis_batch" not in st.session_state:
        st.session_state.latest_analysis_batch = []

    # =========================================================================
    # STEP 1: UPLOAD
    # =========================================================================
    st.markdown("### Step 1: Upload Bird Photographs")

    uploaded_files = st.file_uploader(
        "Select one or more photographs (JPG, JPEG, PNG)",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True,
        key=f"bird_uploader_{st.session_state.uploader_nonce}",
        help="Duplicate files are automatically skipped. Uploaded images are analyzed in memory and not saved permanently to disk.",
    )

    duplicate_msgs: List[str] = []
    invalid_msgs: List[str] = []

    if uploaded_files:
        for uf in uploaded_files:
            uf_id = getattr(uf, "file_id", None) or f"{uf.name}:{uf.size}"
            if uf_id in st.session_state.seen_widget_file_ids:
                continue
            st.session_state.seen_widget_file_ids.add(uf_id)
            _stage_image_bytes(
                raw_bytes=uf.getvalue(),
                filename=uf.name,
                staged=st.session_state.staged_uploads,
                duplicate_names=duplicate_msgs,
                invalid_names=invalid_msgs,
            )

    with st.expander("Optional: Load Bundled Verification Sample Images"):
        sel_samples = st.multiselect(
            "Choose sample images to queue for analysis",
            options=list(SAMPLE_TEST_OPTIONS.keys()),
            key="sample_multiselect",
        )
        if st.button("Add Selected Samples to Upload Queue", key="btn_add_samples"):
            for label in sel_samples:
                path = os.path.join("sample_images", SAMPLE_TEST_OPTIONS[label])
                if os.path.exists(path):
                    with open(path, "rb") as f:
                        _stage_image_bytes(
                            raw_bytes=f.read(),
                            filename=SAMPLE_TEST_OPTIONS[label],
                            staged=st.session_state.staged_uploads,
                            duplicate_names=duplicate_msgs,
                            invalid_names=invalid_msgs,
                        )
            st.rerun()

    if duplicate_msgs:
        st.warning(f"Skipped duplicate file(s) already in queue: {', '.join(duplicate_msgs)}")
    if invalid_msgs:
        st.error(f"Rejected invalid or corrupted image file(s): {', '.join(invalid_msgs)}")

    staged_items = list(st.session_state.staged_uploads.values())

    if staged_items:
        head_c1, head_c2 = st.columns([3, 1])
        with head_c1:
            st.markdown(f"**Staged Queue ({len(staged_items)} image(s) ready)**")
        with head_c2:
            if st.button("Clear Queue", key="btn_clear_queue", width="stretch"):
                st.session_state.staged_uploads = {}
                st.session_state.seen_widget_file_ids = set()
                st.session_state.uploader_nonce += 1
                st.rerun()

        cols_per_row = 3
        for start in range(0, len(staged_items), cols_per_row):
            row_cols = st.columns(cols_per_row)
            for col_idx, item in enumerate(staged_items[start : start + cols_per_row]):
                with row_cols[col_idx]:
                    with st.container(border=True):
                        preview_img = ImageOps.exif_transpose(Image.open(io.BytesIO(item["bytes"])))
                        st.image(preview_img, width="stretch")
                        st.markdown(f"**{item['filename']}**")
                        st.caption(f"{item['dimensions']} • {item['size_label']}")
                        if st.button("Remove", key=f"rm_{item['hash'][:12]}", width="stretch"):
                            st.session_state.staged_uploads.pop(item["hash"], None)
                            st.rerun()
    else:
        st.info("No images queued yet. Upload JPG, JPEG, or PNG files above to begin.")

    st.markdown("---")

    # =========================================================================
    # STEP 2: ANALYZE
    # =========================================================================
    st.markdown("### Step 2: Analyze Images")
    analyze_col, info_col = st.columns([1.2, 2.2])
    with analyze_col:
        analyze_clicked = st.button(
            f"Analyze Images ({len(staged_items)})",
            type="primary",
            disabled=(len(staged_items) == 0),
            width="stretch",
            key="btn_analyze_images",
        )
    with info_col:
        st.caption(
            f"Active OOD Confidence Threshold: **{conf_threshold * 100:.0f}%** "
            f"(adjust in sidebar). Results are saved to local SQLite history automatically."
        )

    if analyze_clicked and staged_items:
        batch_results: List[Dict[str, Any]] = []
        progress_bar = st.progress(0.0, text="Starting analysis pipeline...")
        status_box = st.empty()

        total = len(staged_items)
        for idx, item in enumerate(staged_items):
            fname = item["filename"]
            status_box.info(f"Processing image {idx + 1} of {total}: `{fname}`...")

            try:
                with Image.open(io.BytesIO(item["bytes"])) as raw_img:
                    pil_img = ImageOps.exif_transpose(raw_img).convert("RGB")

                pred = classifier.predict(
                    image=pil_img,
                    confidence_threshold=conf_threshold,
                    top_k=5,
                )

                det_status = pred.get("detection_status", "ERROR")
                bird_detected = bool(pred.get("bird_detected", False))
                is_uncertain = bool(pred.get("is_uncertain", True))
                top_conf = float(pred.get("top_confidence", 0.0))
                conf_pct = pred.get("confidence_percent", f"{top_conf * 100:.1f}%")
                detected_birds = pred.get("detected_birds", [])
                detected_non_birds = pred.get("detected_non_birds", [])
                status_msg = pred.get("status_message", "")

                if bird_detected and not is_uncertain:
                    pred_species = pred.get("top_species", "Verified Bird")
                    ref_data = pred.get("reference_data") or get_species_metadata(pred_species) or {}
                    sci_name = ref_data.get("scientific_name", "")
                    short_desc = _build_short_description(pred_species, ref_data)
                elif det_status == "NO_BIRD":
                    pred_species = "No Bird Detected"
                    sci_name = ""
                    short_desc = ""
                elif det_status == "UNCERTAIN_BIRD":
                    pred_species = "Uncertain Bird Detection"
                    sci_name = ""
                    short_desc = ""
                else:
                    pred_species = "Unknown / Unsupported Species"
                    sci_name = ""
                    short_desc = ""

                conf_status = classify_confidence_status(
                    bird_detected=bird_detected,
                    detection_status=det_status,
                    is_uncertain=is_uncertain,
                    confidence=top_conf,
                )

                boxes = [b.get("box") for b in detected_birds if b.get("box")]
                analysis_id = save_analysis_record({
                    "filename": fname,
                    "image_dimensions": item["dimensions"],
                    "file_size_bytes": item["size_bytes"],
                    "predicted_species": pred_species,
                    "scientific_name": sci_name,
                    "confidence": top_conf,
                    "confidence_percent": conf_pct,
                    "confidence_status": conf_status,
                    "detection_status": det_status,
                    "bird_detected": bird_detected,
                    "is_uncertain": is_uncertain,
                    "bird_count": len(detected_birds),
                    "status_message": status_msg,
                    "species_description": short_desc,
                    "bounding_boxes": boxes,
                    "top_predictions": pred.get("top_predictions", []) if (bird_detected and not is_uncertain) else [],
                })

                annotated_img = draw_bird_bounding_boxes(pil_img, detected_birds)
                annotated_bytes = None
                if annotated_img is not None:
                    buf = io.BytesIO()
                    annotated_img.save(buf, format="JPEG", quality=90)
                    annotated_bytes = buf.getvalue()

                batch_results.append({
                    "analysis_id": analysis_id,
                    "filename": fname,
                    "dimensions": item["dimensions"],
                    "size_label": item["size_label"],
                    "original_bytes": item["bytes"],
                    "annotated_bytes": annotated_bytes,
                    "detection_status": det_status,
                    "bird_detected": bird_detected,
                    "is_uncertain": is_uncertain,
                    "predicted_species": pred_species,
                    "scientific_name": sci_name,
                    "confidence": top_conf,
                    "confidence_percent": conf_pct,
                    "confidence_status": conf_status,
                    "status_message": status_msg,
                    "short_description": short_desc,
                    "detected_birds": detected_birds,
                    "detected_non_birds": detected_non_birds,
                    "max_bird_detection_score": pred.get("max_bird_detection_score", 0.0),
                    "normalized_entropy": pred.get("normalized_entropy", 0.0),
                    "top_predictions": pred.get("top_predictions", []),
                    "error": None,
                })
            except Exception as exc:
                batch_results.append({
                    "analysis_id": None,
                    "filename": fname,
                    "dimensions": item["dimensions"],
                    "size_label": item["size_label"],
                    "original_bytes": item["bytes"],
                    "error": f"Failed to process `{fname}`: {exc}",
                })

            progress_bar.progress((idx + 1) / total, text=f"Completed {idx + 1} of {total} image(s)")

        status_box.success(f"Analysis finished for {total} image(s) and saved to Analysis History.")
        st.session_state.latest_analysis_batch = batch_results
        # Reset staged queue so duplicate processing is prevented on accidental re-clicks
        st.session_state.staged_uploads = {}
        st.session_state.seen_widget_file_ids = set()
        st.session_state.uploader_nonce += 1

    # =========================================================================
    # STEP 3: RESULTS
    # =========================================================================
    results_batch = st.session_state.latest_analysis_batch
    if results_batch:
        st.markdown("---")
        st.markdown(f"### Step 3: Identification Results ({len(results_batch)} Image(s))")

        for r_idx, res in enumerate(results_batch):
            if res.get("error"):
                st.error(res["error"])
                continue

            with st.container(border=True):
                img_col, res_col = st.columns([1, 1.35], gap="large")

                with img_col:
                    if res.get("annotated_bytes"):
                        img_tab1, img_tab2 = st.tabs(["Detected Bounding Box", "Original Image"])
                        with img_tab1:
                            st.image(res["annotated_bytes"], width="stretch")
                        with img_tab2:
                            st.image(res["original_bytes"], width="stretch")
                    else:
                        st.image(res["original_bytes"], width="stretch")
                    st.caption(
                        f"Filename: `{res['filename']}` • {res['dimensions']} • {res['size_label']} • ID: `{res['analysis_id']}`"
                    )

                with res_col:
                    det_status = res["detection_status"]
                    is_uncertain = res["is_uncertain"]
                    bird_detected = res["bird_detected"]

                    # Case A: No bird detected
                    if det_status == "NO_BIRD":
                        nb_items = res.get("detected_non_birds", [])
                        nb_note = ""
                        if nb_items:
                            nb_text = ", ".join(f"{html.escape(x['label'])} ({html.escape(x['score_percent'])})" for x in nb_items)
                            nb_note = f"<br><b>Detected Non-Avian Objects:</b> {nb_text}"

                        st.markdown(
                            f'<div class="panel-danger">'
                            f'<span class="badge-pill badge-rejected">Rejected • Non-Bird Image</span>'
                            f'<div class="species-heading" style="color:#991B1B;font-size:1.35rem;">{html.escape(res["status_message"])}</div>'
                            f'<p style="color:#7F1D1D;font-size:0.9rem;margin:6px 0;">'
                            f'<b>Confidence Status:</b> {html.escape(res["confidence_status"])}{nb_note}'
                            f'</p>'
                            f'<p style="color:#7F1D1D;font-size:0.82rem;margin:6px 0 0 0;">'
                            f'Species identification was intentionally withheld because Stage 1 found no bird in this frame.'
                            f'</p>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

                    # Case B: Bird detector uncertain
                    elif det_status == "UNCERTAIN_BIRD":
                        det_score_pct = f"{res.get('max_bird_detection_score', 0.0) * 100:.1f}%"
                        st.markdown(
                            f'<div class="panel-warning">'
                            f'<span class="badge-pill badge-uncertain">Uncertain Detection • OOD Guard</span>'
                            f'<div class="species-heading" style="color:#92400E;font-size:1.35rem;">{html.escape(res["status_message"])}</div>'
                            f'<p style="color:#78350F;font-size:0.9rem;margin:6px 0;">'
                            f'<b>Stage 1 Bird Score:</b> {det_score_pct} • <b>Status:</b> {html.escape(res["confidence_status"])}'
                            f'</p>'
                            f'<p style="color:#78350F;font-size:0.82rem;margin:6px 0 0 0;">'
                            f'No species prediction is shown because the bird could not be confirmed clearly.'
                            f'</p>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

                    # Case C: Bird detected, but species is uncertain / unsupported (OOD)
                    elif not bird_detected or is_uncertain:
                        st.markdown(
                            f'<div class="panel-warning">'
                            f'<span class="badge-pill badge-uncertain">Uncertainty / OOD Rejection</span>'
                            f'<div class="species-heading" style="color:#92400E;font-size:1.35rem;">{html.escape(res["status_message"])}</div>'
                            f'<p style="color:#78350F;font-size:0.9rem;margin:6px 0;">'
                            f'<b>Top Confidence:</b> {html.escape(res["confidence_percent"])} '
                            f'(Cutoff: {conf_threshold * 100:.0f}%, Entropy: {res["normalized_entropy"]:.3f})<br>'
                            f'<b>Confidence Status:</b> {html.escape(res["confidence_status"])}'
                            f'</p>'
                            f'<p style="color:#78350F;font-size:0.82rem;margin:6px 0 0 0;">'
                            f'To prevent incorrect identification, species name and biological description are omitted when the model is uncertain.'
                            f'</p>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

                    # Case D: Confident verified identification
                    else:
                        meter_w = max(0.0, min(100.0, res["confidence"] * 100.0))
                        st.markdown(
                            f'<div class="panel-success">'
                            f'<span class="badge-pill badge-verified">Verified Bird Identification</span>'
                            f'<div class="species-heading">{html.escape(res["predicted_species"])}</div>'
                            f'<div class="species-sci">{html.escape(res["scientific_name"])}</div>'
                            f'<div class="conf-bar-wrap">'
                            f'<div style="display:flex;justify-content:space-between;font-size:0.82rem;margin-bottom:5px;">'
                            f'<span><b>Confidence Status:</b> {html.escape(res["confidence_status"])}</span>'
                            f'<span style="font-family:JetBrains Mono,monospace;font-weight:700;color:#133E2B;">{html.escape(res["confidence_percent"])}</span>'
                            f'</div>'
                            f'<div class="conf-bar-track"><div class="conf-bar-fill" style="width:{meter_w:.1f}%;"></div></div>'
                            f'</div>'
                            f'<div style="font-size:0.88rem;color:#14281D;line-height:1.55;margin-top:8px;">'
                            f'<b>Species Summary:</b> {html.escape(res["short_description"])}'
                            f'</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

                        # Multi-bird breakdown if more than one bird was detected
                        det_birds = res.get("detected_birds", [])
                        if len(det_birds) > 1:
                            with st.expander(f"Detected Birds Breakdown ({len(det_birds)} birds in frame)"):
                                for b in det_birds:
                                    b_sp = "Uncertain / Unsupported" if b["is_uncertain"] else b["top_species"]
                                    st.markdown(
                                        f"- **Bird #{b['bird_index']}** (Detector: {b.get('detection_percent', 'N/A')}): "
                                        f"**{b_sp}** — {b['confidence_percent']}"
                                    )

                        # Top-5 Candidates chart for verified prediction
                        if res.get("top_predictions") and PLOTLY_AVAILABLE:
                            import pandas as pd
                            top_df = pd.DataFrame(res["top_predictions"])
                            fig = px.bar(
                                top_df,
                                x="confidence",
                                y="species",
                                orientation="h",
                                text="confidence_percent",
                                title="Top-5 Species Probabilities",
                                color="confidence",
                                color_continuous_scale=["#95D5B2", "#52B788", "#2D6A4F", "#133E2B"],
                            )
                            fig.update_layout(
                                yaxis={"categoryorder": "total ascending", "title": ""},
                                xaxis={"title": ""},
                                height=190,
                                margin=dict(l=0, r=10, t=30, b=5),
                                paper_bgcolor="rgba(0,0,0,0)",
                                plot_bgcolor="rgba(0,0,0,0)",
                                coloraxis_showscale=False,
                                font=dict(family="Plus Jakarta Sans", color="#162A22", size=11),
                            )
                            fig.update_traces(textposition="outside")
                            st.plotly_chart(fig, width="stretch", key=f"res_top5_{r_idx}_{res['analysis_id']}")
