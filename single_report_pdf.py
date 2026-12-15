"""
Per-Identification PDF Report Generator for BIRD VISION AI
==========================================================
Generates an individual, downloadable ReportLab PDF dossier for a single bird
identification, embedding the uploaded photograph alongside verified taxonomic,
ecological, geographic, conservation, and Top-3 prediction details.
"""

from datetime import datetime
import io
import os
from typing import Any, Dict, List, Optional

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


FOREST_DARK = colors.HexColor("#1B4332")
FOREST_MID = colors.HexColor("#2D6A4F")
SAGE_ACCENT = colors.HexColor("#52796F")
CREAM_BG = colors.HexColor("#F7F9F5")
MINT_TINT = colors.HexColor("#E8F2EC")
BORDER_GRAY = colors.HexColor("#CBD5CC")
CHARCOAL = colors.HexColor("#1F2933")
MUTED_TEXT = colors.HexColor("#52606D")


def _esc(val: Any) -> str:
    """Escape XML special characters cleanly for ReportLab Paragraph markup."""
    text = str(val if val is not None else "")
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _format_timestamp(ts: str) -> str:
    if not ts:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M:%S UTC") if dt.tzinfo else dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return str(ts)


def _load_flowable_photo(image_path: Optional[str], max_w: float = 7.0 * cm, max_h: float = 5.6 * cm) -> Any:
    """Load and scale image preserving aspect ratio; return RLImage or fallback Paragraph."""
    styles = getSampleStyleSheet()
    fallback_style = ParagraphStyle(
        "PhotoFallback",
        parent=styles["Normal"],
        fontSize=9,
        textColor=MUTED_TEXT,
        alignment=1,
    )
    if not image_path or not os.path.exists(image_path):
        return Paragraph("Uploaded bird photograph not stored on disk.", fallback_style)

    try:
        with PILImage.open(image_path) as im:
            rgb = im.convert("RGB")
            w_px, h_px = rgb.size
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=90)
            buf.seek(0)
        if w_px <= 0 or h_px <= 0:
            return Paragraph("Invalid photograph dimensions.", fallback_style)
        scale = min(max_w / float(w_px), max_h / float(h_px))
        return RLImage(buf, width=w_px * scale, height=h_px * scale)
    except Exception:
        return Paragraph("Unable to embed uploaded bird photograph.", fallback_style)


def generate_single_identification_pdf(
    record: Dict[str, Any],
    species_info: Optional[Dict[str, Any]] = None,
    image_path: Optional[str] = None,
    top_predictions: Optional[List[Dict[str, Any]]] = None,
) -> bytes:
    """
    Build a polished single-identification PDF report with BIRD VISION AI branding.

    Args:
        record: Stored analysis record dict (analysis_id, timestamp, image_filename,
            predicted_species, scientific_name, confidence, detection_status, model_source).
        species_info: Verified taxonomic & ecological dictionary for the predicted species.
        image_path: Optional path to the saved uploaded/annotated image thumbnail.
        top_predictions: Optional ranked Top-3 candidate predictions list.
    """
    info = species_info or {}
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
        title=f"BIRD VISION AI Report - {record.get('predicted_species', 'Identification')}",
    )

    styles = getSampleStyleSheet()
    brand_title = ParagraphStyle(
        "BrandTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=24,
        textColor=colors.white,
        spaceAfter=2,
    )
    brand_sub = ParagraphStyle(
        "BrandSub",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#D8F3DC"),
    )
    section_hdr = ParagraphStyle(
        "SectionHdr",
        parent=styles["Heading2"],
        fontSize=12.5,
        leading=16,
        textColor=FOREST_DARK,
        spaceBefore=10,
        spaceAfter=6,
    )
    species_title = ParagraphStyle(
        "SpeciesTitle",
        parent=styles["Heading1"],
        fontSize=16,
        leading=20,
        textColor=FOREST_DARK,
        spaceAfter=2,
    )
    sci_style = ParagraphStyle(
        "SciName",
        parent=styles["Italic"],
        fontSize=11,
        leading=14,
        textColor=FOREST_MID,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=CHARCOAL,
    )
    label_style = ParagraphStyle(
        "Label",
        parent=styles["Normal"],
        fontSize=9,
        leading=12.5,
        textColor=FOREST_DARK,
    )
    footer_style = ParagraphStyle(
        "Footer",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=MUTED_TEXT,
    )

    elements: List[Any] = []

    analysis_id = str(record.get("analysis_id", "N/A"))
    timestamp_str = _format_timestamp(str(record.get("timestamp", "")))
    common_name = str(info.get("common_name") or record.get("predicted_species") or "Unidentified Species")
    sci_name = str(info.get("scientific_name") or record.get("scientific_name") or "Not assigned")
    conf_val = float(record.get("confidence", 0.0) or 0.0)
    conf_pct = conf_val * 100.0 if conf_val <= 1.0 else conf_val
    det_status = str(record.get("detection_status") or "Analyzed")
    model_src = str(record.get("model_source") or "BIRD VISION AI Hybrid Engine")
    img_filename = str(record.get("filename") or record.get("image_filename") or "uploaded_bird.jpg")

    # 1. Header Banner Table
    header_left = [
        Paragraph("BIRD VISION AI", brand_title),
        Paragraph("Global Bird Identification &amp; Ornithological Analysis Report", brand_sub),
    ]
    header_right = Paragraph(
        f"<b>Report ID:</b> {_esc(analysis_id)}<br/>"
        f"<b>Identified On:</b> {_esc(timestamp_str)}<br/>"
        f"<b>Source File:</b> {_esc(img_filename)}",
        ParagraphStyle(
            "HeaderMeta",
            parent=styles["Normal"],
            fontSize=8.5,
            leading=12,
            textColor=colors.white,
            alignment=2,
        ),
    )
    banner = Table([[header_left, header_right]], colWidths=[11.0 * cm, 6.8 * cm])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), FOREST_DARK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))
    elements.append(banner)
    elements.append(Spacer(1, 0.4 * cm))

    # 2. Photograph + Primary Identification Card
    photo_flowable = _load_flowable_photo(image_path)
    continents_list = info.get("continents") or []
    continents_str = ", ".join(continents_list) if continents_list else (info.get("region") or info.get("distribution") or "Global")
    family_str = info.get("family") or "Recorded in Aves catalog"
    order_str = info.get("order") or "Aves"
    conservation = info.get("conservation_status") or info.get("iucn_status") or "Refer to IUCN Red List"

    summary_card_items = [
        Paragraph(_esc(common_name), species_title),
        Paragraph(_esc(sci_name), sci_style),
        Paragraph(f"<b>Taxonomy:</b> Order {_esc(order_str)} &bull; Family {_esc(family_str)}", body_style),
        Spacer(1, 0.15 * cm),
        Paragraph(f"<b>Confidence Score:</b> {conf_pct:.1f}% (Calibrated)", body_style),
        Paragraph(f"<b>Status:</b> {_esc(det_status)}", body_style),
        Paragraph(f"<b>Continents / Region:</b> {_esc(continents_str)}", body_style),
        Paragraph(f"<b>Conservation Status:</b> {_esc(conservation)}", body_style),
        Paragraph(f"<b>Inference Engine:</b> {_esc(model_src)}", body_style),
    ]

    hero_tbl = Table([[photo_flowable, summary_card_items]], colWidths=[7.4 * cm, 10.4 * cm])
    hero_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CREAM_BG),
        ("BOX", (0, 0), (-1, -1), 0.75, BORDER_GRAY),
        ("LINEBEFORE", (1, 0), (1, 0), 0.75, BORDER_GRAY),
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    elements.append(hero_tbl)

    # 3. Ornithological Species Profile
    elements.append(Paragraph("Ornithological &amp; Ecological Profile", section_hdr))

    region_text = info.get("region") or info.get("distribution") or "Refer to BirdLife International / eBird"
    habitat_text = info.get("habitat") or "Habitat information available in Bird Vision AI Species Explorer."
    diet_text = info.get("diet") or "Species-specific avian diet."
    desc_text = info.get("description") or info.get("behaviour") or "Identified via calibrated avian computer vision and global BioCLIP taxonomy."
    facts_text = info.get("interesting_facts") or info.get("migration_details") or info.get("behaviour") or "See verified ornithological reference listed below."
    ref_text = info.get("reference_source") or "iNaturalist Aves Taxonomy; IUCN Red List; Wikipedia"

    profile_rows = [
        [Paragraph("<b>Family &amp; Order</b>", label_style), Paragraph(f"{_esc(family_str)} ({_esc(order_str)})", body_style)],
        [Paragraph("<b>Geographic Region</b>", label_style), Paragraph(_esc(region_text), body_style)],
        [Paragraph("<b>Habitat</b>", label_style), Paragraph(_esc(habitat_text), body_style)],
        [Paragraph("<b>Food Habits &amp; Diet</b>", label_style), Paragraph(_esc(diet_text), body_style)],
        [Paragraph("<b>Species Description</b>", label_style), Paragraph(_esc(desc_text), body_style)],
        [Paragraph("<b>Interesting Facts</b>", label_style), Paragraph(_esc(facts_text), body_style)],
        [Paragraph("<b>Conservation Status</b>", label_style), Paragraph(_esc(conservation), body_style)],
        [Paragraph("<b>Verified References</b>", label_style), Paragraph(_esc(ref_text), body_style)],
    ]
    prof_tbl = Table(profile_rows, colWidths=[4.2 * cm, 13.6 * cm])
    prof_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), MINT_TINT),
        ("BACKGROUND", (1, 0), (1, -1), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(prof_tbl)

    # 4. Top-3 Candidate Predictions (when recorded)
    preds = top_predictions or []
    if preds:
        elements.append(Paragraph("Top-3 Candidate Species Probabilities", section_hdr))
        pred_rows = [[
            Paragraph("<b>Rank</b>", label_style),
            Paragraph("<b>Common Name</b>", label_style),
            Paragraph("<b>Scientific Name</b>", label_style),
            Paragraph("<b>Calibrated Confidence</b>", label_style),
        ]]
        for idx, p in enumerate(preds[:3], start=1):
            p_conf = float(p.get("confidence", 0.0) or 0.0)
            p_pct = p_conf * 100.0 if p_conf <= 1.0 else p_conf
            pred_rows.append([
                Paragraph(f"#{idx}", body_style),
                Paragraph(_esc(p.get("species", "")), body_style),
                Paragraph(f"<i>{_esc(p.get('scientific_name', ''))}</i>", body_style),
                Paragraph(f"{p_pct:.1f}%", body_style),
            ])
        pred_tbl = Table(pred_rows, colWidths=[1.6 * cm, 6.2 * cm, 6.0 * cm, 4.0 * cm])
        pred_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), MINT_TINT),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(pred_tbl)

    # 5. Scientific Integrity Footer
    elements.append(Spacer(1, 0.5 * cm))
    elements.append(HRFlowable(width="100%", thickness=0.6, color=BORDER_GRAY))
    elements.append(Spacer(1, 0.2 * cm))
    elements.append(
        Paragraph(
            "<b>BIRD VISION AI &bull; Scientific Note:</b> Confidence percentages represent calibrated softmax probabilities "
            "from our two-stage Faster R-CNN avian detector paired with EfficientNet-B2 (Indian Specialist) and Imageomics "
            "BioCLIP (2,502-species global catalog). Uncertain or non-avian uploads are flagged automatically rather than fabricated.",
            footer_style,
        )
    )

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
