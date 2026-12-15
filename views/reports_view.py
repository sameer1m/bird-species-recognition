"""
Downloadable Reports View
=========================
Exports actual analysis results and biodiversity metrics as PDF (ReportLab),
CSV, and HTML.
"""

import datetime

import streamlit as st

from biodiversity import compute_biodiversity_dataframe
from history_store import get_all_history, get_dashboard_summary, get_verified_records
from report_generator import (
    REPORTLAB_AVAILABLE,
    generate_analysis_csv,
    generate_analysis_html,
    generate_analysis_pdf,
    records_to_dataframe,
)
from ui_styles import render_page_banner


def render_reports_page() -> None:
    """Render the Downloadable Reports page."""
    render_page_banner(
        pill="Export & Documentation • Real Analysis Data",
        title="Downloadable Reports",
        subtitle="Generate publication-ready PDF, CSV, and HTML reports directly from your recorded bird identification analyses.",
    )

    records = get_all_history()
    if not records:
        st.markdown(
            '<div class="empty-state">'
            '<div style="font-size:2.8rem;">📥</div>'
            '<h3>No Analysis Data to Export</h3>'
            '<p>Analyze one or more bird photographs on the <b>Bird Identification</b> page first to generate PDF, CSV, and HTML reports.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    summary = get_dashboard_summary(records)
    verified = get_verified_records(records)
    bio_df, bio_metrics = compute_biodiversity_dataframe(verified)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    st.markdown("#### Report Contents Preview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Images Included", summary["total_images_analyzed"])
    c2.metric("Verified Detections", summary["verified_identifications"])
    c3.metric("Unique Species", summary["unique_species_identified"])
    c4.metric("Shannon Index (H')", f"{bio_metrics['shannon_index']:.4f}" if not bio_df.empty else "N/A")

    csv_data = generate_analysis_csv(records)
    html_data = generate_analysis_html(records)

    dl1, dl2, dl3 = st.columns(3)
    with dl1:
        if REPORTLAB_AVAILABLE:
            pdf_bytes = generate_analysis_pdf(records)
            st.download_button(
                label="Download PDF Report (.pdf)",
                data=pdf_bytes,
                file_name=f"bird_identification_report_{stamp}.pdf",
                mime="application/pdf",
                width="stretch",
                key="dl_report_pdf",
            )
        else:
            st.error("ReportLab is not installed; PDF export is unavailable.")

    with dl2:
        st.download_button(
            label="Download CSV Results (.csv)",
            data=csv_data,
            file_name=f"bird_identification_results_{stamp}.csv",
            mime="text/csv",
            width="stretch",
            key="dl_report_csv",
        )

    with dl3:
        st.download_button(
            label="Download HTML Report (.html)",
            data=html_data,
            file_name=f"bird_identification_report_{stamp}.html",
            mime="text/html",
            width="stretch",
            key="dl_report_html",
        )

    st.markdown("#### Included Analysis Records")
    st.dataframe(records_to_dataframe(records), width="stretch", hide_index=True)

    with st.expander("Preview HTML Report"):
        st.iframe(html_data, height=560)
