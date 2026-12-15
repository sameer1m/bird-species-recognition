"""
Species Explorer View
=====================
Searchable and filterable catalog of Indian bird species backed strictly by
the authoritative ornithological registry in species_data.py.
"""

import html
import os

import streamlit as st

from species_data import (
    get_all_supported_species,
    get_complete_species_dossier,
    get_species_metadata,
)
from ui_styles import load_local_image, render_page_banner


# Only map verified local species images to their exact matching species
LOCAL_SPECIES_IMAGES = {
    "Indian Peafowl": os.path.join("sample_images", "sample_indian_peafowl.jpg"),
    "House Sparrow": os.path.join("sample_images", "sample_house_sparrow.jpg"),
    "Common Myna": os.path.join("sample_images", "sample_common_myna.jpg"),
    "White-throated Kingfisher": os.path.join("sample_images", "sample_kingfisher.jpg"),
    "Bar-headed Goose": os.path.join("sample_images", "sample_bar_headed_goose.jpg"),
    "Northern Shoveler": os.path.join("sample_images", "test_shoveler.jpg"),
    "Demoiselle Crane": os.path.join("sample_images", "test_crane.jpg"),
}


def render_species_explorer() -> None:
    """Render the searchable, filterable Indian Bird Species Explorer."""
    render_page_banner(
        pill="Authoritative Ornithological Registry",
        title="Species Explorer",
        subtitle="Explore verified Indian resident and migratory bird species with taxonomy, habitat, distribution, and conservation records.",
    )

    all_species = get_all_supported_species()

    # Build enriched records once
    catalog = []
    iucn_options = set()
    for sp_name in all_species:
        meta = get_species_metadata(sp_name) or {}
        dossier = get_complete_species_dossier(sp_name)
        iucn_val = meta.get("iucn_status", "Least Concern (LC)")
        iucn_options.add(iucn_val)
        catalog.append({
            "common_name": sp_name,
            "scientific_name": dossier["scientific_name"],
            "category": meta.get("category", "Resident"),
            "status_in_india": meta.get("status_in_india", "Resident"),
            "iucn_status": iucn_val,
            "habitat": dossier["habitat"],
            "distribution": dossier["indian_distribution"],
            "migration": dossier["migration_details"],
            "description": dossier["plumage_and_dimorphism"],
            "diet": dossier["diet"],
            "order": dossier["order"],
            "family": dossier["family"],
            "reference": dossier["reference_source"],
            "image_path": LOCAL_SPECIES_IMAGES.get(sp_name),
        })

    # Search & Filter Controls
    f1, f2, f3 = st.columns([2, 1, 1])
    with f1:
        search_q = st.text_input(
            "Search species",
            placeholder="Search by common name, scientific name, habitat, or state...",
            key="explorer_search",
        )
    with f2:
        cat_filter = st.selectbox(
            "Residency Status",
            options=["All", "Resident", "Migratory"],
            key="explorer_category",
        )
    with f3:
        iucn_filter = st.selectbox(
            "IUCN Status",
            options=["All"] + sorted(iucn_options),
            key="explorer_iucn",
        )

    q_lower = search_q.strip().lower()
    filtered = []
    for item in catalog:
        if cat_filter != "All" and item["category"] != cat_filter:
            continue
        if iucn_filter != "All" and item["iucn_status"] != iucn_filter:
            continue
        if q_lower:
            haystack = " ".join([
                item["common_name"],
                item["scientific_name"],
                item["habitat"],
                item["distribution"],
                item["description"],
            ]).lower()
            if q_lower not in haystack:
                continue
        filtered.append(item)

    st.caption(f"Showing **{len(filtered)}** of **{len(catalog)}** curated Indian bird species.")

    if not filtered:
        st.info("No species match your current search or filter criteria. Try clearing the search box.")
        return

    for item in filtered:
        with st.container(border=True):
            img_col, info_col = st.columns([0.85, 2.15], gap="medium")

            with img_col:
                img = load_local_image(item["image_path"]) if item["image_path"] else None
                if img is not None:
                    st.image(img, width="stretch", caption=item["common_name"])
                else:
                    st.markdown(
                        '<div class="studio-card-cream" style="text-align:center;padding:34px 12px;margin-bottom:0;">'
                        '<div style="font-size:2.2rem;">🪶</div>'
                        '<div style="font-size:0.78rem;color:#4A6356;font-weight:600;margin-top:6px;">'
                        'No local reference image bundled'
                        '</div>'
                        '</div>',
                        unsafe_allow_html=True,
                    )

            with info_col:
                badge_cls = "badge-migrant" if item["category"] == "Migratory" else "badge-verified"
                st.markdown(
                    f'<div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px;">'
                    f'<div>'
                    f'<h3 style="font-family:Fraunces,serif;margin:0;color:#133E2B;">{html.escape(item["common_name"])}</h3>'
                    f'<div style="font-style:italic;color:#2D6A4F;font-size:0.95rem;margin-bottom:8px;">{html.escape(item["scientific_name"])} '
                    f'<span style="font-style:normal;color:#4A6356;font-size:0.82rem;">({html.escape(item["order"])} • {html.escape(item["family"])})</span></div>'
                    f'</div>'
                    f'<div style="display:flex;gap:6px;flex-wrap:wrap;">'
                    f'<span class="badge-pill {badge_cls}">{html.escape(item["status_in_india"])}</span>'
                    f'<span class="badge-pill badge-mint">IUCN: {html.escape(item["iucn_status"])}</span>'
                    f'</div>'
                    f'</div>'
                    f'<div class="meta-grid">'
                    f'<div class="meta-box"><b>Habitat</b><span>{html.escape(item["habitat"])}</span></div>'
                    f'<div class="meta-box"><b>Distribution in India</b><span>{html.escape(item["distribution"])}</span></div>'
                    f'</div>'
                    f'<div style="font-size:0.88rem;color:#14281D;line-height:1.55;margin-top:6px;">'
                    f'<b>Description:</b> {html.escape(item["description"])} '
                    f'<span style="color:#4A6356;">(Diet: {html.escape(item["diet"])})</span>'
                    f'</div>'
                    f'<div style="font-size:0.76rem;color:#4A6356;margin-top:6px;">'
                    f'<b>Reference:</b> {html.escape(item["reference"])}'
                    f'</div>',
                    unsafe_allow_html=True,
                )
