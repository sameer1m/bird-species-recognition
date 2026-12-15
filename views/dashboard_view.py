"""
Dashboard View
==============
Displays real-time KPIs, species distribution charts, biodiversity metrics,
and recent analysis history computed strictly from persisted analysis records.
"""

import html
from typing import Callable

import pandas as pd
import streamlit as st

try:
    import plotly.express as px
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

from biodiversity import compute_biodiversity_dataframe
from history_store import get_all_history, get_dashboard_summary, get_verified_records
from report_generator import records_to_dataframe
from ui_styles import STUDIO_SUBTITLE, STUDIO_TITLE, render_page_banner


def render_dashboard(navigate_to: Callable[[str], None]) -> None:
    """Render the main Dashboard page using actual SQLite analysis records."""
    render_page_banner(
        pill="Observatory Overview • Live Analytics",
        title=STUDIO_TITLE,
        subtitle=f"{STUDIO_SUBTITLE} — Live metrics computed strictly from your analyzed photographs.",
    )

    records = get_all_history()
    summary = get_dashboard_summary(records)

    if summary["total_images_analyzed"] == 0:
        st.markdown(
            '<div class="empty-state">'
            '<div style="font-size:2.8rem;">🪶</div>'
            '<h3>No Images Analyzed Yet</h3>'
            '<p>'
            'Your dashboard populates automatically from real bird identification runs. '
            'Upload photographs on the <b>Bird Identification</b> page to view species distribution, '
            'confidence metrics, and biodiversity indices.'
            '</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        c1, c2, c3 = st.columns([1, 1.2, 1])
        with c2:
            if st.button("Go to Bird Identification", type="primary", width="stretch"):
                navigate_to("Bird Identification")
        return

    # Row 1: Primary KPI Cards
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        st.markdown(
            f'<div class="kpi-card forest">'
            f'<div class="kpi-label">Images Analyzed</div>'
            f'<div class="kpi-value">{summary["total_images_analyzed"]}</div>'
            f'<div class="kpi-sub">Total uploaded runs</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-label">Bird Detections</div>'
            f'<div class="kpi-value">{summary["total_bird_detections"]}</div>'
            f'<div class="kpi-sub">{summary["verified_identifications"]} verified runs</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="kpi-card mint">'
            f'<div class="kpi-label">Unique Species</div>'
            f'<div class="kpi-value">{summary["unique_species_identified"]}</div>'
            f'<div class="kpi-sub">Confirmed taxa</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-label">Avg Confidence</div>'
            f'<div class="kpi-value">{html.escape(summary["average_confidence_percent"])}</div>'
            f'<div class="kpi-sub">Across verified birds</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k5:
        top_sp = html.escape(summary["most_frequent_species"])
        top_cnt = summary["most_frequent_count"]
        st.markdown(
            f'<div class="kpi-card amber">'
            f'<div class="kpi-label">Top Detected Species</div>'
            f'<div class="kpi-value" style="font-size:1.15rem;line-height:1.25;">{top_sp}</div>'
            f'<div class="kpi-sub">{top_cnt} detection(s)</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # Row 2: Species Distribution Chart + Biodiversity Summary
    verified = get_verified_records(records)
    bio_df, bio_metrics = compute_biodiversity_dataframe(verified)

    col_chart, col_bio = st.columns([1.45, 1], gap="medium")

    with col_chart:
        st.markdown("#### Species Distribution")
        if bio_df.empty:
            st.info("No verified species identifications yet. Uncertain or non-bird uploads are excluded from species distribution.")
        elif PLOTLY_AVAILABLE:
            fig = px.bar(
                bio_df,
                x="Count",
                y="Species",
                orientation="h",
                text="Percentage (%)",
                color="Count",
                color_continuous_scale=["#95D5B2", "#52B788", "#2D6A4F", "#133E2B"],
            )
            fig.update_layout(
                yaxis={"categoryorder": "total ascending", "title": ""},
                xaxis={"title": "Verified Detections", "dtick": 1},
                height=340,
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FCFBF7",
                coloraxis_showscale=False,
                margin=dict(l=10, r=20, t=18, b=14),
                font=dict(family="Plus Jakarta Sans", color="#162A22"),
            )
            fig.update_traces(textposition="outside")
            st.plotly_chart(fig, width="stretch")
        else:
            st.dataframe(bio_df, width="stretch", hide_index=True)

    with col_bio:
        st.markdown("#### Biodiversity Snapshot")
        st.markdown(
            f'<div class="studio-card">'
            f'<div class="meta-grid">'
            f'<div class="meta-box"><b>Species Richness (S)</b><span>{bio_metrics["species_richness"]}</span></div>'
            f'<div class="meta-box"><b>Shannon Index (H\')</b><span>{bio_metrics["shannon_index"]:.4f}</span></div>'
            f'<div class="meta-box"><b>Pielou Evenness (J\')</b><span>{bio_metrics["evenness"]:.4f}</span></div>'
            f'<div class="meta-box"><b>Simpson (1 - D)</b><span>{bio_metrics["simpson_diversity"]:.4f}</span></div>'
            f'</div>'
            f'<div style="font-size:0.8rem;color:#4A6356;margin-top:8px;line-height:1.5;">'
            f'Indices are computed strictly from the <b>{bio_metrics["total_observations"]}</b> verified bird identification(s) '
            f'in your analyzed image dataset.'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        b_col1, b_col2 = st.columns(2)
        with b_col1:
            if st.button("Analyze More Images", width="stretch"):
                navigate_to("Bird Identification")
        with b_col2:
            if st.button("Biodiversity Analytics", width="stretch"):
                navigate_to("Biodiversity Analytics")

    # Row 3: Recent Analysis History
    st.markdown("#### Recent Analysis History")
    recent_df = records_to_dataframe(records[:10])
    st.dataframe(recent_df, width="stretch", hide_index=True)
