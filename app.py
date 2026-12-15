"""
Bird Identification Studio – Indian Bird Species Recognition and Biodiversity Analysis
======================================================================================
Main Streamlit application entry point.
Handles model resource caching, SQLite initialization, sidebar navigation,
and routing across modular page views.
"""

import os
import streamlit as st

from history_store import get_all_history, get_dashboard_summary, init_db
from model import BirdClassifier
from ui_styles import STUDIO_TITLE, inject_studio_css, load_local_image
from views.about_view import render_about_page
from views.biodiversity_view import render_biodiversity_analytics
from views.dashboard_view import render_dashboard
from views.history_view import render_history_page
from views.identify_view import render_identify_page
from views.reports_view import render_reports_page
from views.species_explorer_view import render_species_explorer


st.set_page_config(
    page_title="Bird Identification Studio • Indian Avifauna & Biodiversity",
    page_icon="🪶",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_studio_css()
init_db()


@st.cache_resource(show_spinner="Loading Bird Detection & Species Classification models...")
def load_bird_classifier() -> BirdClassifier:
    """Load and cache the two-stage BirdClassifier once across Streamlit reruns."""
    weights_candidate = os.path.join("models", "efficientnet_b0_indian_birds.pth")
    weights_path = weights_candidate if os.path.exists(weights_candidate) else None
    mapping_candidate = os.path.join("models", "efficientnet_b0_indian_birds_species.json")
    mapping_path = mapping_candidate if os.path.exists(mapping_candidate) else None

    return BirdClassifier(
        weights_path=weights_path,
        mapping_path=mapping_path,
        model_name="efficientnet_b0",
    )


classifier = load_bird_classifier()

PAGES = [
    "Dashboard",
    "Bird Identification",
    "Species Explorer",
    "Biodiversity Analytics",
    "Analysis History",
    "Downloadable Reports",
    "About Project",
]

if "current_page" not in st.session_state:
    st.session_state.current_page = "Dashboard"
if "conf_threshold" not in st.session_state:
    st.session_state.conf_threshold = 0.50


def navigate_to(page_name: str) -> None:
    """Switch active page cleanly."""
    if page_name in PAGES:
        st.session_state.current_page = page_name
        st.rerun()


# -----------------------------------------------------------------------------
# Sidebar Navigation & Model Controls
# -----------------------------------------------------------------------------
all_records = get_all_history()
summary = get_dashboard_summary(all_records)

with st.sidebar:
    logo = load_local_image(os.path.join("assets", "logo.png"))
    if logo is not None:
        st.image(logo, width=64)

    st.markdown(
        f'<div class="sidebar-brand">'
        f'<div class="sidebar-brand-title">{STUDIO_TITLE}</div>'
        f'<div class="sidebar-brand-sub">Indian Avifauna &amp; Biodiversity</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    current_idx = PAGES.index(st.session_state.current_page) if st.session_state.current_page in PAGES else 0
    selected_page = st.radio(
        "Navigation",
        options=PAGES,
        index=current_idx,
        label_visibility="collapsed",
        key="sidebar_nav_radio",
    )
    if selected_page != st.session_state.current_page:
        st.session_state.current_page = selected_page
        st.rerun()

    st.markdown("---")
    st.markdown("#### Model Controls")
    conf_threshold = st.slider(
        "OOD Confidence Threshold",
        min_value=0.20,
        max_value=0.95,
        value=float(st.session_state.conf_threshold),
        step=0.05,
        key="sidebar_threshold_slider",
        help="Predictions below this confidence trigger the uncertainty / OOD safeguard.",
    )
    st.session_state.conf_threshold = conf_threshold

    device_name = getattr(classifier, "device", "CPU")
    st.markdown(
        f'<div class="sidebar-stat-box">'
        f'<b>Images Analyzed:</b> {summary["total_images_analyzed"]}<br>'
        f'<b>Unique Species:</b> {summary["unique_species_identified"]}<br>'
        f'<b>Threshold:</b> {conf_threshold * 100:.0f}%<br>'
        f'<b>Device:</b> <code>{device_name}</code>'
        f'</div>',
        unsafe_allow_html=True,
    )
    st.caption("UN SDG 15 • Life on Land • Local SQLite Storage")


# -----------------------------------------------------------------------------
# Page Router
# -----------------------------------------------------------------------------
page = st.session_state.current_page

if page == "Dashboard":
    render_dashboard(navigate_to)
elif page == "Bird Identification":
    render_identify_page(classifier=classifier, conf_threshold=conf_threshold)
elif page == "Species Explorer":
    render_species_explorer()
elif page == "Biodiversity Analytics":
    render_biodiversity_analytics()
elif page == "Analysis History":
    render_history_page()
elif page == "Downloadable Reports":
    render_reports_page()
elif page == "About Project":
    render_about_page()
