"""
Analysis History View
=====================
SQLite-backed record browser supporting search, species/status filtering,
result inspection, individual deletion, and confirmed bulk clear.
"""

import html

import streamlit as st

from history_store import (
    clear_all_history,
    delete_analysis_record,
    get_all_history,
    search_history,
)
from report_generator import records_to_dataframe
from ui_styles import render_page_banner


def render_history_page() -> None:
    """Render the Analysis History management page."""
    render_page_banner(
        pill="Local SQLite Persistence • Metadata Only",
        title="Analysis History",
        subtitle="Review, search, filter, and manage past identification runs. Uploaded images are not stored permanently on disk.",
    )

    all_records = get_all_history()
    if not all_records:
        st.markdown(
            '<div class="empty-state">'
            '<div style="font-size:2.8rem;">🗂️</div>'
            '<h3>Analysis History is Empty</h3>'
            '<p>Once you analyze images on the <b>Bird Identification</b> page, each result is recorded here with a unique Analysis ID.</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    species_options = ["All"] + sorted({r["predicted_species"] for r in all_records})
    status_options = ["All"] + sorted({r["detection_status"] for r in all_records})

    s1, s2, s3 = st.columns([2, 1.2, 1])
    with s1:
        search_q = st.text_input(
            "Search history",
            placeholder="Search by Analysis ID, filename, species, or scientific name...",
            key="hist_search",
        )
    with s2:
        sp_filter = st.selectbox("Filter by Species", options=species_options, key="hist_species_filter")
    with s3:
        st_filter = st.selectbox("Filter by Detection Status", options=status_options, key="hist_status_filter")

    filtered = search_history(
        query=search_q,
        species_filter=sp_filter,
        status_filter=st_filter,
    )

    st.caption(f"Showing **{len(filtered)}** of **{len(all_records)}** stored record(s).")

    # Summary table
    table_df = records_to_dataframe(filtered)
    st.dataframe(table_df, width="stretch", hide_index=True)

    # Detailed Inspection & Individual Record Deletion
    st.markdown("#### Inspect or Delete Individual Records")
    if not filtered:
        st.info("No records match your current search or filters.")
    else:
        for rec in filtered:
            aid = rec["analysis_id"]
            label = f"{rec['analyzed_at']} • {rec['filename']} → {rec['predicted_species']} ({rec['confidence_percent']}) [{aid}]"
            with st.expander(label):
                c_left, c_right = st.columns([2.5, 1])
                with c_left:
                    sci = html.escape(rec.get("scientific_name") or "—")
                    desc = html.escape(rec.get("species_description") or "No species description recorded (uncertain or rejected frame).")
                    st.markdown(
                        f"**Analysis ID:** `{aid}`  \n"
                        f"**Date & Time:** {rec['analyzed_at']}  \n"
                        f"**Filename:** `{rec['filename']}` ({rec['image_dimensions']})  \n"
                        f"**Predicted Species:** {rec['predicted_species']} (*{sci}*)  \n"
                        f"**Confidence:** {rec['confidence_percent']} — {rec['confidence_status']}  \n"
                        f"**Detection Status:** `{rec['detection_status']}` ({rec['status_message']})  \n"
                        f"**Notes:** {desc}"
                    )
                with c_right:
                    if st.button("Delete Record", key=f"del_rec_{aid}", width="stretch"):
                        delete_analysis_record(aid)
                        st.success(f"Deleted record `{aid}`.")
                        st.rerun()

    # Clear All History with Explicit Confirmation
    st.markdown("---")
    with st.expander("Clear All Analysis History"):
        st.warning("This action permanently deletes all analysis records from the local SQLite database.")
        confirm_clear = st.checkbox(
            "I confirm I want to permanently delete all analysis history records.",
            key="confirm_clear_history_chk",
        )
        if st.button("Clear History", disabled=not confirm_clear, key="btn_clear_all_history"):
            deleted = clear_all_history()
            st.success(f"Cleared {deleted} record(s) from history.")
            st.rerun()
