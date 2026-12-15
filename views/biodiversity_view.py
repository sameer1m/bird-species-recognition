"""
Biodiversity Analytics View
===========================
Calculates ecological diversity metrics strictly from actual verified bird
identifications stored in the local analysis database.
"""

import streamlit as st

try:
    import plotly.express as px
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

from biodiversity import compute_biodiversity_dataframe
from history_store import get_all_history, get_verified_records
from ui_styles import render_page_banner


def render_biodiversity_analytics() -> None:
    """Render the Biodiversity Analytics page using verified detection counts."""
    render_page_banner(
        pill="Ecological Informatics • Real Dataset Metrics",
        title="Biodiversity Analytics",
        subtitle="Species richness, frequency distributions, and Shannon / Simpson diversity indices computed from actual verified bird identifications.",
    )

    records = get_all_history()
    verified = get_verified_records(records)
    excluded_count = len(records) - len(verified)

    if not verified:
        st.markdown(
            '<div class="empty-state">'
            '<div style="font-size:2.8rem;">📊</div>'
            '<h3>No Verified Species Detections Available</h3>'
            '<p>'
            'Biodiversity indices are calculated strictly from verified bird identifications. '
            'Analyze bird photographs on the <b>Bird Identification</b> page first.'
            '</p>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    summary_df, metrics = compute_biodiversity_dataframe(verified)

    # KPI Row
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        sub = f"Excluded {excluded_count} uncertain/non-bird" if excluded_count > 0 else "All analyzed images verified"
        st.markdown(
            f'<div class="kpi-card forest">'
            f'<div class="kpi-label">Verified Detections (N)</div>'
            f'<div class="kpi-value">{metrics["total_observations"]}</div>'
            f'<div class="kpi-sub">{sub}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="kpi-card">'
            f'<div class="kpi-label">Species Count (S)</div>'
            f'<div class="kpi-value">{metrics["species_richness"]}</div>'
            f'<div class="kpi-sub">Unique identified species</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="kpi-card mint">'
            f'<div class="kpi-label">Shannon Diversity (H\')</div>'
            f'<div class="kpi-value">{metrics["shannon_index"]:.4f}</div>'
            f'<div class="kpi-sub">Pielou Evenness J\': {metrics["evenness"]:.4f}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f'<div class="kpi-card amber">'
            f'<div class="kpi-label">Simpson Diversity (1 - D)</div>'
            f'<div class="kpi-value">{metrics["simpson_diversity"]:.4f}</div>'
            f'<div class="kpi-sub">Dominance D: {metrics["simpson_dominance"]:.4f}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # Charts Row
    ch1, ch2 = st.columns([1.25, 1], gap="medium")
    chart_palette = ["#133E2B", "#1B4332", "#2D6A4F", "#40916C", "#52B788", "#74C69D", "#95D5B2", "#B7E4C7"]

    with ch1:
        if PLOTLY_AVAILABLE:
            fig_bar = px.bar(
                summary_df,
                x="Count",
                y="Species",
                orientation="h",
                text="Percentage (%)",
                title="Species Frequency Distribution",
                color="Count",
                color_continuous_scale=["#95D5B2", "#52B788", "#2D6A4F", "#133E2B"],
            )
            fig_bar.update_layout(
                yaxis={"categoryorder": "total ascending", "title": ""},
                xaxis={"title": "Count", "dtick": 1},
                height=380,
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FCFBF7",
                coloraxis_showscale=False,
                margin=dict(l=10, r=18, t=40, b=12),
                font=dict(family="Plus Jakarta Sans", color="#162A22"),
            )
            fig_bar.update_traces(textposition="outside")
            st.plotly_chart(fig_bar, width="stretch")

    with ch2:
        if PLOTLY_AVAILABLE:
            fig_pie = px.pie(
                summary_df,
                names="Species",
                values="Count",
                title="Species Share (Relative Abundance)",
                hole=0.45,
                color_discrete_sequence=chart_palette,
            )
            fig_pie.update_layout(
                height=380,
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FCFBF7",
                margin=dict(l=10, r=10, t=40, b=12),
                font=dict(family="Plus Jakarta Sans", color="#162A22"),
            )
            st.plotly_chart(fig_pie, width="stretch")

    # Species Frequency Table
    st.markdown("#### Species Frequency & Relative Abundance Table")
    st.dataframe(summary_df, width="stretch", hide_index=True)

    # Diversity Summary
    h_val = metrics["shannon_index"]
    if metrics["species_richness"] <= 1:
        interpretation = "Only a single verified species has been recorded so far (H' = 0.0, D = 1.0)."
    elif h_val >= 2.0:
        interpretation = "The analyzed dataset exhibits relatively high species diversity and balanced representation."
    elif h_val >= 1.0:
        interpretation = "The analyzed dataset shows moderate diversity across the detected species."
    else:
        interpretation = "The analyzed dataset is concentrated in a small number of dominant species."

    st.markdown("#### Diversity Summary")
    st.markdown(
        f'<div class="studio-card">'
        f'<p style="margin:0 0 10px 0;color:#14281D;line-height:1.6;">{interpretation}</p>'
        f'<ul style="color:#4A6356;line-height:1.75;margin:0;padding-left:20px;">'
        f'<li><b>Species Count (S = {metrics["species_richness"]}):</b> Number of distinct verified bird species in the analyzed dataset.</li>'
        f'<li><b>Shannon Diversity Index (H\' = {metrics["shannon_index"]:.4f}):</b> Computed as <code>H\' = - &Sigma; pᵢ &middot; ln(pᵢ)</code>; Pielou\'s evenness <code>J\' = {metrics["evenness"]:.4f}</code>.</li>'
        f'<li><b>Simpson Diversity Index (1 - D = {metrics["simpson_diversity"]:.4f}):</b> Dominance <code>D = {metrics["simpson_dominance"]:.4f}</code>; Inverse Simpson <code>1/D = {metrics["inverse_simpson"]:.4f}</code>.</li>'
        f'</ul>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Mandatory Scientific Scope Disclaimer
    st.markdown(
        '<div class="panel-warning">'
        '<b style="color:#92400E;">Scientific Sampling Scope Notice</b>'
        '<p style="color:#78350F;font-size:0.9rem;line-height:1.55;margin:6px 0 0 0;">'
        'Biodiversity indices calculated from uploaded images represent <b>only the analyzed image dataset</b> and '
        '<b>do not automatically represent the biodiversity of an entire forest, wetland, or geographic region</b>. '
        'Repeated photos of the same bird or selective photography introduce sampling bias; formal ecological surveys '
        'require standardized line transects or fixed-radius point counts.'
        '</p>'
        '</div>',
        unsafe_allow_html=True,
    )
