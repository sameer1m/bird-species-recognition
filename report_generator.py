"""
Report Generation System (PDF, CSV, HTML)
========================================
Generates downloadable reports directly from actual analysis results and
computed biodiversity statistics.
"""

import datetime
import html
import io
from typing import Any, Dict, List

import pandas as pd

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import (
        HRFlowable,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

from biodiversity import compute_biodiversity_dataframe
from history_store import get_dashboard_summary, get_verified_records
from ui_styles import STUDIO_SUBTITLE, STUDIO_TITLE


def records_to_dataframe(records: List[Dict[str, Any]]) -> pd.DataFrame:
    """Convert analysis records into a clean tabular DataFrame for display & CSV export."""
    if not records:
        return pd.DataFrame(
            columns=[
                "Analysis ID",
                "Analysis Date & Time",
                "Filename",
                "Image Size",
                "Detection Status",
                "Predicted Species",
                "Scientific Name",
                "Confidence",
                "Confidence Status",
            ]
        )

    rows = []
    for r in records:
        rows.append({
            "Analysis ID": r.get("analysis_id", ""),
            "Analysis Date & Time": r.get("analyzed_at", ""),
            "Filename": r.get("filename", ""),
            "Image Size": r.get("image_dimensions", ""),
            "Detection Status": r.get("detection_status", ""),
            "Predicted Species": r.get("predicted_species", ""),
            "Scientific Name": r.get("scientific_name", "") or "—",
            "Confidence": r.get("confidence_percent", "0.0%"),
            "Confidence Status": r.get("confidence_status", ""),
        })
    return pd.DataFrame(rows)


def generate_analysis_csv(records: List[Dict[str, Any]]) -> str:
    """Serialize analysis results into CSV text."""
    df = records_to_dataframe(records)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue()


def generate_analysis_html(records: List[Dict[str, Any]]) -> str:
    """Generate a self-contained HTML report from actual analysis results."""
    summary = get_dashboard_summary(records)
    verified = get_verified_records(records)
    bio_df, bio_metrics = compute_biodiversity_dataframe(verified)
    generated_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    rows_html = []
    for r in records:
        sci = html.escape(r.get("scientific_name") or "—")
        rows_html.append(
            "<tr>"
            f"<td><code>{html.escape(r.get('analysis_id', ''))}</code></td>"
            f"<td>{html.escape(r.get('analyzed_at', ''))}</td>"
            f"<td>{html.escape(r.get('filename', ''))}<br><small>{html.escape(r.get('image_dimensions', ''))}</small></td>"
            f"<td><b>{html.escape(r.get('predicted_species', ''))}</b><br><i>{sci}</i></td>"
            f"<td>{html.escape(r.get('confidence_percent', '0.0%'))}<br><small>{html.escape(r.get('confidence_status', ''))}</small></td>"
            f"<td>{html.escape(r.get('detection_status', ''))}</td>"
            "</tr>"
        )

    bio_rows_html = []
    if not bio_df.empty:
        for _, row in bio_df.iterrows():
            bio_rows_html.append(
                "<tr>"
                f"<td>{html.escape(str(row['Species']))}</td>"
                f"<td>{int(row['Count'])}</td>"
                f"<td>{row['Relative Abundance (p_i)']}</td>"
                f"<td>{html.escape(str(row['Percentage (%)']))}</td>"
                "</tr>"
            )

    bio_section = ""
    if not bio_df.empty:
        bio_section = f"""
        <h2>3. Biodiversity Metrics (Analyzed Image Dataset)</h2>
        <div class="kpi-grid">
            <div class="kpi"><span>Species Richness (S)</span><strong>{bio_metrics['species_richness']}</strong></div>
            <div class="kpi"><span>Shannon Index (H')</span><strong>{bio_metrics['shannon_index']:.4f}</strong></div>
            <div class="kpi"><span>Pielou Evenness (J')</span><strong>{bio_metrics['evenness']:.4f}</strong></div>
            <div class="kpi"><span>Simpson Diversity (1-D)</span><strong>{bio_metrics['simpson_diversity']:.4f}</strong></div>
        </div>
        <table>
            <thead><tr><th>Species</th><th>Count</th><th>Relative Abundance (pᵢ)</th><th>Percentage</th></tr></thead>
            <tbody>{''.join(bio_rows_html)}</tbody>
        </table>
        <p class="note">
            <b>Sampling Scope Disclaimer:</b> Biodiversity indices calculated from uploaded images represent only
            the analyzed image dataset and do not automatically represent the true biodiversity of an entire forest or region.
        </p>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(STUDIO_TITLE)} – Analysis Report</title>
<style>
body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #FCFBF7; color: #14281D; margin: 32px; line-height: 1.5; }}
.header {{ background: #133E2B; color: #FFFFFF; padding: 24px 28px; border-radius: 12px; margin-bottom: 24px; }}
.header h1 {{ margin: 0 0 6px 0; font-size: 22px; }}
.header p {{ margin: 0; color: #D8F3DC; font-size: 13px; }}
h2 {{ color: #1B4332; border-bottom: 2px solid #B7E4C7; padding-bottom: 6px; margin-top: 26px; font-size: 17px; }}
.kpi-grid {{ display: grid; grid-template-columns: repeat(4, minmax(140px, 1fr)); gap: 12px; margin: 14px 0 18px 0; }}
.kpi {{ background: #FFFFFF; border: 1px solid #DCE8E0; border-top: 3px solid #40916C; border-radius: 8px; padding: 12px; }}
.kpi span {{ display: block; font-size: 11px; text-transform: uppercase; color: #4A6356; }}
.kpi strong {{ font-size: 19px; color: #133E2B; }}
table {{ width: 100%; border-collapse: collapse; background: #FFFFFF; margin-top: 10px; font-size: 13px; }}
th {{ background: #1B4332; color: #FFFFFF; text-align: left; padding: 9px 10px; }}
td {{ border-bottom: 1px solid #DCE8E0; padding: 8px 10px; vertical-align: top; }}
.note {{ background: #FFFBEB; border: 1px solid #FDE68A; border-left: 4px solid #D97706; padding: 10px 14px; border-radius: 6px; font-size: 12px; margin-top: 14px; }}
</style>
</head>
<body>
<div class="header">
    <h1>{html.escape(STUDIO_TITLE)} – {html.escape(STUDIO_SUBTITLE)}</h1>
    <p>Report Generated: {html.escape(generated_at)} &bull; Based strictly on analyzed image records</p>
</div>

<h2>1. Executive Summary Statistics</h2>
<div class="kpi-grid">
    <div class="kpi"><span>Images Analyzed</span><strong>{summary['total_images_analyzed']}</strong></div>
    <div class="kpi"><span>Bird Detections</span><strong>{summary['total_bird_detections']}</strong></div>
    <div class="kpi"><span>Unique Species</span><strong>{summary['unique_species_identified']}</strong></div>
    <div class="kpi"><span>Avg Confidence</span><strong>{html.escape(summary['average_confidence_percent'])}</strong></div>
</div>
<p><b>Most Frequently Detected Species:</b> {html.escape(summary['most_frequent_species'])} ({summary['most_frequent_count']} verified record(s))</p>

<h2>2. Image Analysis &amp; Species Prediction Log</h2>
<table>
    <thead>
        <tr>
            <th>Analysis ID</th>
            <th>Date &amp; Time</th>
            <th>Uploaded Image</th>
            <th>Prediction &amp; Scientific Name</th>
            <th>Confidence</th>
            <th>Detection Status</th>
        </tr>
    </thead>
    <tbody>
        {''.join(rows_html) if rows_html else '<tr><td colspan="6">No analysis records available.</td></tr>'}
    </tbody>
</table>

{bio_section}
</body>
</html>"""


def generate_analysis_pdf(records: List[Dict[str, Any]]) -> bytes:
    """Generate a ReportLab PDF report from actual analysis results and biodiversity metrics."""
    if not REPORTLAB_AVAILABLE:
        raise RuntimeError("ReportLab is not installed in the Python environment.")

    summary = get_dashboard_summary(records)
    verified = get_verified_records(records)
    bio_df, bio_metrics = compute_biodiversity_dataframe(verified)
    generated_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
        title=f"{STUDIO_TITLE} - Analysis Report",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "StudioTitle",
        parent=styles["Heading1"],
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#133E2B"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "StudioSubtitle",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#4A6356"),
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#1B4332"),
        spaceBefore=12,
        spaceAfter=6,
    )
    cell_style = ParagraphStyle(
        "CellText",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#14281D"),
    )
    note_style = ParagraphStyle(
        "NoteText",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#78350F"),
    )

    story = [
        Paragraph(f"<b>{html.escape(STUDIO_TITLE)}</b>", title_style),
        Paragraph(
            f"{html.escape(STUDIO_SUBTITLE)}<br/>Generated on: {html.escape(generated_at)}",
            subtitle_style,
        ),
        HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#40916C")),
        Spacer(1, 10),
        Paragraph("1. Analysis Summary Statistics", h2_style),
    ]

    summary_data = [
        ["Metric", "Value", "Metric", "Value"],
        [
            "Total Images Analyzed",
            str(summary["total_images_analyzed"]),
            "Total Bird Detections",
            str(summary["total_bird_detections"]),
        ],
        [
            "Unique Species Identified",
            str(summary["unique_species_identified"]),
            "Average Confidence",
            summary["average_confidence_percent"],
        ],
        [
            "Most Frequent Species",
            summary["most_frequent_species"],
            "Top Species Count",
            str(summary["most_frequent_count"]),
        ],
    ]
    summary_table = Table(summary_data, colWidths=[135, 120, 135, 130])
    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#133E2B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#FCFBF7")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B7E4C7")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.extend([summary_table, Spacer(1, 10), Paragraph("2. Uploaded Images & Prediction Results", h2_style)])

    if records:
        pred_rows = [[
            Paragraph("<b>Date &amp; ID</b>", cell_style),
            Paragraph("<b>Image Info</b>", cell_style),
            Paragraph("<b>Predicted Species &amp; Scientific Name</b>", cell_style),
            Paragraph("<b>Confidence</b>", cell_style),
            Paragraph("<b>Detection Status</b>", cell_style),
        ]]
        for r in records:
            sci = html.escape(r.get("scientific_name") or "—")
            pred_rows.append([
                Paragraph(
                    f"{html.escape(r.get('analyzed_at', ''))}<br/><font color='#4A6356'>{html.escape(r.get('analysis_id', ''))}</font>",
                    cell_style,
                ),
                Paragraph(
                    f"<b>{html.escape(r.get('filename', ''))}</b><br/>{html.escape(r.get('image_dimensions', ''))}",
                    cell_style,
                ),
                Paragraph(
                    f"<b>{html.escape(r.get('predicted_species', ''))}</b><br/><i>{sci}</i>",
                    cell_style,
                ),
                Paragraph(
                    f"<b>{html.escape(r.get('confidence_percent', '0.0%'))}</b><br/>{html.escape(r.get('confidence_status', ''))}",
                    cell_style,
                ),
                Paragraph(html.escape(r.get("detection_status", "")), cell_style),
            ])
        pred_table = Table(pred_rows, colWidths=[95, 115, 145, 85, 80], repeatRows=1)
        pred_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D8F3DC")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCE8E0")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FBF9")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ])
        )
        story.append(pred_table)
    else:
        story.append(Paragraph("No images have been analyzed yet.", cell_style))

    if not bio_df.empty:
        story.extend([Spacer(1, 12), Paragraph("3. Biodiversity Metrics (Analyzed Image Dataset)", h2_style)])
        bio_summary_data = [
            ["Species Richness (S)", "Shannon Index (H')", "Pielou Evenness (J')", "Simpson Diversity (1-D)"],
            [
                str(bio_metrics["species_richness"]),
                f"{bio_metrics['shannon_index']:.4f}",
                f"{bio_metrics['evenness']:.4f}",
                f"{bio_metrics['simpson_diversity']:.4f}",
            ],
        ]
        bio_summary_tbl = Table(bio_summary_data, colWidths=[130, 130, 130, 130])
        bio_summary_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B4332")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B7E4C7")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ])
        )
        story.extend([bio_summary_tbl, Spacer(1, 8)])

        dist_rows = [["Species", "Count", "Relative Abundance (p_i)", "Percentage"]]
        for _, row in bio_df.iterrows():
            dist_rows.append([
                str(row["Species"]),
                str(int(row["Count"])),
                str(row["Relative Abundance (p_i)"]),
                str(row["Percentage (%)"]),
            ])
        dist_tbl = Table(dist_rows, colWidths=[220, 80, 120, 100], repeatRows=1)
        dist_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D8F3DC")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCE8E0")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ])
        )
        story.extend([
            dist_tbl,
            Spacer(1, 8),
            Paragraph(
                "<b>Ecological Scope Disclaimer:</b> Biodiversity indices calculated from uploaded images "
                "represent the analyzed image dataset only and do not automatically represent the biodiversity "
                "of an entire forest reserve or geographic region.",
                note_style,
            ),
        ])

    doc.build(story)
    return buf.getvalue()
