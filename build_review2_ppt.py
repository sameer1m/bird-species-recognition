"""
Generate Polished BAI506: Mini Project Review 2 PowerPoint Presentation
=======================================================================
Uses the official BMSIT&M college header banner, Review 1 project title
("Deep Learning-Based Bird Species Recognition"), verified team details & guide name,
crisp live Biodiversity Charts screenshot, IEEE-compliant references, and clean wording.
"""

import os
import shutil
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_PPTX = os.path.join(BASE_DIR, "BIRD_VISION_AI_Review2_Presentation_Polished.pptx")
DL_PPTX = os.path.join(os.path.expanduser("~"), "Downloads", "BIRD_VISION_AI_Review2_Presentation_Polished.pptx")

NAVY = RGBColor(0x1D, 0x35, 0x66)
NAVY_DARK = RGBColor(0x0D, 0x1D, 0x3A)
SKY_BLUE = RGBColor(0x3A, 0x8E, 0xBC)
SLATE_GRAY = RGBColor(0x9C, 0xA5, 0xAF)
FOREST_ACCENT = RGBColor(0x1B, 0x43, 0x32)
MINT_SOFT = RGBColor(0xEA, 0xF4, 0xEE)
LIGHT_CARD = RGBColor(0xF6, 0xF8, 0xFC)
BORDER_GRAY = RGBColor(0xCB, 0xD5, 0xE1)
CHARCOAL = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x47, 0x55, 0x69)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def add_accent_stripes(slide, top_in: float = 0.18):
    segs = [
        (0.45, 4.08, NAVY),
        (4.62, 4.09, SKY_BLUE),
        (8.80, 4.08, SLATE_GRAY),
    ]
    for x, w, col in segs:
        shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(top_in), Inches(w), Inches(0.08))
        shp.fill.solid()
        shp.fill.fore_color.rgb = col
        shp.line.fill.background()


def add_header_and_footer(slide, title_text: str, center_title: bool = False):
    add_accent_stripes(slide, 0.18)

    banner = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(0.30), Inches(12.43), Inches(0.95))
    banner.fill.solid()
    banner.fill.fore_color.rgb = NAVY
    banner.line.color.rgb = NAVY_DARK
    banner.line.width = Pt(1.25)

    tf = banner.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.25)
    tf.margin_right = Inches(0.25)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER if center_title else PP_ALIGN.LEFT
    run = p.add_run()
    run.text = title_text
    run.font.name = "Calibri"
    run.font.size = Pt(34 if center_title else 29)
    run.font.bold = True
    run.font.color.rgb = WHITE

    footer = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(7.05), Inches(12.43), Inches(0.30))
    footer.fill.solid()
    footer.fill.fore_color.rgb = NAVY
    footer.line.color.rgb = NAVY_DARK
    footer.line.width = Pt(1.0)
    ftf = footer.text_frame
    ftf.vertical_anchor = MSO_ANCHOR.MIDDLE
    fp = ftf.paragraphs[0]
    fp.alignment = PP_ALIGN.CENTER
    frun = fp.add_run()
    frun.text = "Department of AI&ML"
    frun.font.name = "Calibri"
    frun.font.size = Pt(12)
    frun.font.bold = True
    frun.font.color.rgb = WHITE


def add_bullet_box(slide, left: float, top: float, width: float, height: float, items, font_size: int = 16):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)

    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        p.line_spacing = 1.2

        if isinstance(item, tuple) and len(item) == 2:
            lead, body = item
            r0 = p.add_run()
            r0.text = f"▪  {lead}: "
            r0.font.name = "Calibri"
            r0.font.size = Pt(font_size)
            r0.font.bold = True
            r0.font.color.rgb = NAVY

            r1 = p.add_run()
            r1.text = body
            r1.font.name = "Calibri"
            r1.font.size = Pt(font_size)
            r1.font.color.rgb = CHARCOAL
        else:
            r = p.add_run()
            r.text = f"•  {item}"
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            r.font.color.rgb = CHARCOAL
    return tb


def add_card(slide, left: float, top: float, width: float, height: float, heading: str, body_items, header_fill=NAVY, bg_fill=LIGHT_CARD, font_size: int = 14):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = bg_fill
    card.line.color.rgb = BORDER_GRAY
    card.line.width = Pt(1.0)

    hdr = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.44))
    hdr.fill.solid()
    hdr.fill.fore_color.rgb = header_fill
    hdr.line.fill.background()
    htf = hdr.text_frame
    htf.vertical_anchor = MSO_ANCHOR.MIDDLE
    htf.margin_left = Inches(0.15)
    hp = htf.paragraphs[0]
    hp.alignment = PP_ALIGN.LEFT
    hr = hp.add_run()
    hr.text = heading
    hr.font.name = "Calibri"
    hr.font.size = Pt(15)
    hr.font.bold = True
    hr.font.color.rgb = WHITE

    add_bullet_box(slide, left + 0.14, top + 0.52, width - 0.28, height - 0.60, body_items, font_size=font_size)


def style_cell(cell, text: str, font_size: int = 12.5, bold: bool = False, color=CHARCOAL, fill_color=None, align=PP_ALIGN.LEFT):
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.10)
    cell.margin_right = Inches(0.10)
    cell.margin_top = Inches(0.06)
    cell.margin_bottom = Inches(0.06)
    if fill_color is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill_color
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = "Calibri"
    r.font.size = Pt(font_size)
    r.font.bold = bold
    r.font.color.rgb = color


def build_title_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    hdr_img = os.path.join(BASE_DIR, "reports", "bmsitm_header.png")
    if os.path.exists(hdr_img):
        slide.shapes.add_picture(hdr_img, Inches(1.18), Inches(0.14), width=Inches(10.98), height=Inches(1.56))

    add_accent_stripes(slide, 1.76)
    banner = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(1.90), Inches(12.43), Inches(0.62))
    banner.fill.solid()
    banner.fill.fore_color.rgb = NAVY
    banner.line.color.rgb = NAVY_DARK
    banner.line.width = Pt(1.25)
    tf = banner.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "BAI506: Mini Project Review 2"
    r.font.name = "Georgia"
    r.font.size = Pt(28)
    r.font.color.rgb = WHITE

    title_tb = slide.shapes.add_textbox(Inches(0.95), Inches(2.68), Inches(11.43), Inches(0.70))
    ttf = title_tb.text_frame
    ttf.word_wrap = True
    tp = ttf.paragraphs[0]
    tp.alignment = PP_ALIGN.CENTER
    tr1 = tp.add_run()
    tr1.text = "Title: "
    tr1.font.name = "Georgia"
    tr1.font.size = Pt(24)
    tr1.font.bold = True
    tr1.font.color.rgb = FOREST_ACCENT
    tr2 = tp.add_run()
    tr2.text = "Deep Learning-Based Bird Species Recognition"
    tr2.font.name = "Georgia"
    tr2.font.size = Pt(24)
    tr2.font.bold = True
    tr2.font.underline = True
    tr2.font.color.rgb = NAVY

    pres_hdr = slide.shapes.add_textbox(Inches(4.40), Inches(3.48), Inches(4.50), Inches(0.38))
    pp = pres_hdr.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    pr = pp.add_run()
    pr.text = "Presented By"
    pr.font.name = "Calibri"
    pr.font.size = Pt(17)
    pr.font.bold = True
    pr.font.color.rgb = CHARCOAL

    members = [
        ("Sameer Gaibisab Mulla", "1BY24AI132"),
        ("Nikhil Y S", "1BY24AI093"),
        ("Nandana H", "1BY25AI420"),
        ("Nataraj K N", "1BY25AI421"),
    ]
    slots_tb = slide.shapes.add_textbox(Inches(2.50), Inches(3.92), Inches(8.30), Inches(1.60))
    stf = slots_tb.text_frame
    stf.word_wrap = True
    for i, (name, usn) in enumerate(members):
        sp = stf.paragraphs[0] if i == 0 else stf.add_paragraph()
        sp.alignment = PP_ALIGN.CENTER
        sp.space_after = Pt(6)
        sr = sp.add_run()
        sr.text = f"{name}      {usn}"
        sr.font.name = "Calibri"
        sr.font.size = Pt(16)
        sr.font.bold = True
        sr.font.color.rgb = CHARCOAL

    guide_tb = slide.shapes.add_textbox(Inches(2.80), Inches(5.72), Inches(7.70), Inches(1.20))
    gtf = guide_tb.text_frame
    gtf.word_wrap = True
    gp0 = gtf.paragraphs[0]
    gp0.alignment = PP_ALIGN.CENTER
    gr0 = gp0.add_run()
    gr0.text = "Under the guidance of"
    gr0.font.name = "Calibri"
    gr0.font.size = Pt(17)
    gr0.font.bold = True
    gr0.font.color.rgb = CHARCOAL

    gp1 = gtf.add_paragraph()
    gp1.alignment = PP_ALIGN.CENTER
    gp1.space_before = Pt(6)
    gr1 = gp1.add_run()
    gr1.text = "Dr. Vani Krishnaswamy Y"
    gr1.font.name = "Calibri"
    gr1.font.size = Pt(16.5)
    gr1.font.bold = True
    gr1.font.color.rgb = NAVY

    gp2 = gtf.add_paragraph()
    gp2.alignment = PP_ALIGN.CENTER
    gp2.space_before = Pt(3)
    gr2 = gp2.add_run()
    gr2.text = "Department of AI&ML, BMSIT&M"
    gr2.font.name = "Calibri"
    gr2.font.size = Pt(12.5)
    gr2.font.color.rgb = MUTED


def build_content_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "CONTENT", center_title=True)

    topics = [
        "Introduction",
        "Literature Survey",
        "Problem Statement and Objectives",
        "Proposed Methodology",
        "Implementation",
        "Experimental Results & Live Demo Showcase",
        "Conclusion",
        "SDG Mapping",
        "References (IEEE Format)",
    ]
    tb = slide.shapes.add_textbox(Inches(1.05), Inches(1.55), Inches(11.2), Inches(5.2))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, t in enumerate(topics):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(12)
        r = p.add_run()
        r.text = f"•   {t}"
        r.font.name = "Calibri"
        r.font.size = Pt(21)
        r.font.bold = True
        r.font.color.rgb = CHARCOAL


def build_intro_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "INTRODUCTION")

    add_card(
        slide,
        0.55,
        1.48,
        7.45,
        5.25,
        "About Our Project",
        [
            ("Why Birds Matter", "Birds react quickly to changes in forests, wetlands, and climate, so counting them helps track nature's health."),
            ("Why AI Is Needed", "Many bird species look very similar, and manual counting by experts takes a lot of time and effort."),
            ("What We Started With (Review 1)", "In Review 1, we studied 5 research papers, planned a CNN classifier, and designed biodiversity metrics (Richness, Shannon, Simpson)."),
            ("What We Built in Review 2", "We built BIRD VISION AI — a complete web platform that checks if a bird is in the photo, identifies 2,502 global birds across all 7 continents, and calculates real biodiversity."),
            ("Key Result", "Gives honest confidence scores, rejects non-bird photos (like people), and lets users download a PDF report for every bird found."),
        ],
        header_fill=NAVY,
        font_size=14,
    )

    stats = [
        ("2,502  —  Global Bird Species", "Covers all 7 continents worldwide", NAVY),
        ("33  —  Indian Bird Specialist", "Trained carefully on Indian species", FOREST_ACCENT),
        ("81.4%  —  Selective Accuracy", "At 50% confidence cutoff (Indian Test)", SKY_BLUE),
        ("PDF Report  —  Instant Download", "Includes bird photo, habitat, diet & facts", NAVY),
    ]
    y = 1.48
    for title_line, sub, col in stats:
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.25), Inches(y), Inches(4.55), Inches(1.18))
        box.adjustments[0] = 0.08
        box.fill.solid()
        box.fill.fore_color.rgb = MINT_SOFT if col == FOREST_ACCENT else LIGHT_CARD
        box.line.color.rgb = col
        box.line.width = Pt(1.5)
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = Inches(0.18)
        p0 = tf.paragraphs[0]
        r0 = p0.add_run()
        r0.text = title_line
        r0.font.name = "Calibri"
        r0.font.size = Pt(17)
        r0.font.bold = True
        r0.font.color.rgb = col
        p1 = tf.add_paragraph()
        r1 = p1.add_run()
        r1.text = sub
        r1.font.name = "Calibri"
        r1.font.size = Pt(13)
        r1.font.color.rgb = CHARCOAL
        y += 1.35


def build_lit_survey_limitations(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "LITERATURE SURVEY")

    sub = slide.shapes.add_textbox(Inches(0.55), Inches(1.34), Inches(12.2), Inches(0.38))
    r = sub.text_frame.paragraphs[0].add_run()
    r.text = "- Limitations of the Existing System"
    r.font.name = "Calibri"
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.color.rgb = NAVY

    rows_data = [
        ("Paper Studied (Review 1)", "What They Used", "Problems & Gaps Found"),
        (
            "[1] Feng et al., SPIE AEMCSE, 2024",
            "EfficientNet-B0 + MLP; 87.3% validation accuracy",
            "Stops at naming the bird; does not calculate biodiversity metrics or focus on regional birds.",
        ),
        (
            "[2] Mochurad & Svystovych, J. Eng., 2024",
            "EfficientNet-B5 two-phase training on 525 global birds",
            "Heavy model size; no biodiversity calculation or non-bird filtering.",
        ),
        (
            "[3] Huang & Basanta, IEEE Access, 2021",
            "Inception-ResNet-v2 on 29 Taiwan endemic birds (98.39%)",
            "Small local dataset; does not support Indian or worldwide birds and gives no diversity summary.",
        ),
        (
            "[4] Alswaitti et al., IJECE, 2022",
            "Compared ML, CNN, and transfer learning on 180 birds",
            "Only a comparison paper; no working web app or downloadable biodiversity report.",
        ),
        (
            "[5] Gavali & Banu, Traitement du Signal, 2024",
            "Deep CNN + Inception for Indian birds (~92% accuracy)",
            "Very small dataset with few species; no confidence calibration or rejection of non-birds.",
        ),
    ]

    table_shape = slide.shapes.add_table(len(rows_data), 3, Inches(0.55), Inches(1.80), Inches(12.23), Inches(4.95))
    tbl = table_shape.table
    tbl.columns[0].width = Inches(3.55)
    tbl.columns[1].width = Inches(3.85)
    tbl.columns[2].width = Inches(4.83)

    for r_idx, row in enumerate(rows_data):
        is_hdr = r_idx == 0
        bg = NAVY if is_hdr else (WHITE if r_idx % 2 == 1 else LIGHT_CARD)
        for c_idx, val in enumerate(row):
            style_cell(
                tbl.cell(r_idx, c_idx),
                val,
                font_size=13 if is_hdr else 12,
                bold=is_hdr or c_idx == 0,
                color=WHITE if is_hdr else (NAVY if c_idx == 0 else CHARCOAL),
                fill_color=bg,
            )


def build_lit_survey_outcome(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "LITERATURE SURVEY")

    sub = slide.shapes.add_textbox(Inches(0.55), Inches(1.34), Inches(12.2), Inches(0.38))
    r = sub.text_frame.paragraphs[0].add_run()
    r.text = "- Outcome of the Literature Survey"
    r.font.name = "Calibri"
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.color.rgb = NAVY

    outcomes = [
        ("Most Papers Stop at Classification", "None of the surveyed papers ([1]–[5]) turn detected birds into ecological biodiversity measures like Shannon or Simpson indices."),
        ("Single Models Guess on Non-Birds", "Normal CNN classifiers assume every uploaded image is a bird, so they give wrong bird names for people, pets, or scenery."),
        ("Small Datasets Cause Wrong Confidence", "Uncalibrated models often display 95%+ confidence even on blurry or unknown species. Proper splitting and Temperature Scaling fix this."),
        ("Regional + Global Coverage Together", "Training a fine-tuned model on 33 Indian birds (EfficientNet-B2) and combining it with BioCLIP gives both local accuracy and global reach (2,502 birds)."),
        ("Clear Need for an End-to-End Web App", "Teachers and field users need a simple web app to upload images, check real facts, view diversity charts, and download clean PDF reports."),
    ]
    add_bullet_box(slide, 0.65, 1.88, 12.0, 4.90, outcomes, font_size=15.5)


def build_problem_objectives(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "PROBLEM STATEMENT AND OBJECTIVES")

    ps = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(1.42), Inches(12.23), Inches(1.35))
    ps.adjustments[0] = 0.05
    ps.fill.solid()
    ps.fill.fore_color.rgb = LIGHT_CARD
    ps.line.color.rgb = NAVY
    ps.line.width = Pt(1.5)
    tf = ps.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.20)
    tf.margin_right = Inches(0.20)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = "Problem Statement: "
    r0.font.name = "Calibri"
    r0.font.size = Pt(16)
    r0.font.bold = True
    r0.font.color.rgb = NAVY
    r1 = p0.add_run()
    r1.text = (
        "Existing bird identification systems struggle to identify similar species accurately, detect non-bird photos, "
        "cover international birds, and support real-time biodiversity monitoring and PDF reporting."
    )
    r1.font.name = "Calibri"
    r1.font.size = Pt(15.5)
    r1.font.color.rgb = CHARCOAL

    add_card(
        slide,
        0.55,
        2.96,
        6.00,
        3.84,
        "Project Objectives",
        [
            ("Clean Bird Dataset", "Collect and clean Indian and global bird images with zero duplicate photos across train, validation, and test sets."),
            ("Accurate & Honest AI", "Train EfficientNet models, add bird detection to block non-birds, and calibrate confidence scores."),
            ("Global Bird Support", "Identify not only Indian species, but also birds across all 7 continents worldwide."),
        ],
        header_fill=NAVY,
        font_size=14,
    )

    add_card(
        slide,
        6.78,
        2.96,
        6.00,
        3.84,
        "Web App & Ecological Objectives",
        [
            ("Biodiversity Metrics", "Calculate Species Richness (S), Relative Abundance (p_i), Shannon Index (H'), and Simpson Index (1 - D)."),
            ("Rich Web Dashboard", "Build an easy-to-use website with Bird of the Day, Continent Explorer, and History."),
            ("Per-Bird PDF Report", "Generate a separate downloadable PDF for each bird with its photo, family, habitat, diet, and facts."),
        ],
        header_fill=FOREST_ACCENT,
        font_size=14,
    )


def build_methodology_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "PROPOSED METHODOLOGY")

    sub = slide.shapes.add_textbox(Inches(0.55), Inches(1.32), Inches(12.2), Inches(0.35))
    r = sub.text_frame.paragraphs[0].add_run()
    r.text = "How Our System Works Step-by-Step"
    r.font.name = "Calibri"
    r.font.size = Pt(17)
    r.font.bold = True
    r.font.color.rgb = NAVY

    steps = [
        ("1. Upload Photo", "User uploads JPG/PNG.\nChecked for size &\nfile errors.", NAVY),
        ("2. Find the Bird", "Faster R-CNN checks if\na bird is present and\ncrops around it.", SKY_BLUE),
        ("3A. Indian Model", "EfficientNet-B2 checks\n33 Indian birds\n(calibrated score).", FOREST_ACCENT),
        ("3B. Global Model", "BioCLIP checks 2,502\nworldwide birds\nacross 7 continents.", FOREST_ACCENT),
        ("4. Final Result", "Shows bird details &\nPDF report, or abstains\nif confidence < 50%.", NAVY),
    ]
    x = 0.55
    for idx, (head, desc, col) in enumerate(steps):
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.78), Inches(2.22), Inches(1.68))
        box.adjustments[0] = 0.08
        box.fill.solid()
        box.fill.fore_color.rgb = col
        box.line.fill.background()
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = Inches(0.10)
        tf.margin_right = Inches(0.10)
        p0 = tf.paragraphs[0]
        p0.alignment = PP_ALIGN.CENTER
        r0 = p0.add_run()
        r0.text = head
        r0.font.name = "Calibri"
        r0.font.size = Pt(14.5)
        r0.font.bold = True
        r0.font.color.rgb = WHITE

        p1 = tf.add_paragraph()
        p1.alignment = PP_ALIGN.CENTER
        p1.space_before = Pt(6)
        r1 = p1.add_run()
        r1.text = desc
        r1.font.name = "Calibri"
        r1.font.size = Pt(12)
        r1.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

        if idx < len(steps) - 1:
            arr = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.27), Inches(2.46), Inches(0.24), Inches(0.32))
            arr.fill.solid()
            arr.fill.fore_color.rgb = SLATE_GRAY
            arr.line.fill.background()
        x += 2.55

    add_card(
        slide,
        0.55,
        3.74,
        5.95,
        3.08,
        "What We Improved From Review 1 to Review 2",
        [
            ("Review 1 Status -> Completed", "In Review 1, dataset prep, model training, biodiversity, and UI were planned. All are now built and tested."),
            ("Stopped Fake Guesses", "Added Faster R-CNN so human/non-bird photos get rejected right away instead of giving a random bird name."),
            ("Improved Global Coverage", "Expanded identification from local Indian birds to 2,502 global bird species across all 7 continents."),
        ],
        header_fill=NAVY,
        font_size=13.5,
    )

    add_card(
        slide,
        6.78,
        3.74,
        6.00,
        3.08,
        "Biodiversity & Reporting Pipeline",
        [
            ("Verified Bird Facts", "Every bird result shows family, continent/region, habitat, diet, interesting facts, and IUCN conservation status."),
            ("Real Diversity Formulas", "Uses Richness (S), Shannon (H' = -sum p_i ln p_i), and Simpson (1 - sum p_i^2) only from verified birds."),
            ("Single Bird PDF", "Saves a clean thumbnail and exports an individual PDF report with the uploaded photo for each bird."),
        ],
        header_fill=FOREST_ACCENT,
        font_size=13.5,
    )


def build_implementation_work_done(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "IMPLEMENTATION — WHAT WE DID IN REVIEW 2")

    rows = [
        ("Review 1 Plan", "What We Completed in Review 2", "Status", "Key Details"),
        (
            "Dataset collection & cleaning",
            "Curated 1,192 Indian + 174 global open-license photos",
            "Done",
            "846 Train / 173 Val / 173 Test; removed duplicate images across splits.",
        ),
        (
            "Model training & comparison",
            "Trained EfficientNet-B0 vs B2 + added BioCLIP",
            "Done",
            "Chose EfficientNet-B2 (84.39% Top-3) + BioCLIP (2,502 global birds).",
        ),
        (
            "Confidence & non-bird check",
            "Added BirdDetector + Temperature Scaling calibration",
            "Done",
            "Blocks human/object images; lowered Test ECE from 0.1148 to 0.0547.",
        ),
        (
            "Biodiversity module",
            "Built real-time Richness, Shannon & Simpson analytics",
            "Done",
            "Computes diversity charts & habitat distribution from verified uploads.",
        ),
        (
            "Web app & PDF export",
            "Built FastAPI + React app & Download Bird Report (PDF)",
            "Done",
            "Dashboard (Bird of the Day, 7 Continents), Explorer, SQLite History & PDFs.",
        ),
    ]

    tbl_shp = slide.shapes.add_table(len(rows), 4, Inches(0.55), Inches(1.48), Inches(12.23), Inches(5.25))
    tbl = tbl_shp.table
    widths = [2.65, 3.85, 1.15, 4.58]
    for i, w in enumerate(widths):
        tbl.columns[i].width = Inches(w)

    for r_i, row in enumerate(rows):
        is_hdr = r_i == 0
        bg = NAVY if is_hdr else (WHITE if r_i % 2 == 1 else LIGHT_CARD)
        for c_i, val in enumerate(row):
            cell_bg = bg
            cell_col = WHITE if is_hdr else CHARCOAL
            if not is_hdr and c_i == 2:
                cell_bg = MINT_SOFT
                cell_col = FOREST_ACCENT
            style_cell(
                tbl.cell(r_i, c_i),
                val,
                font_size=13 if is_hdr else 12.5,
                bold=is_hdr or c_i in (0, 2),
                color=cell_col,
                fill_color=cell_bg,
                align=PP_ALIGN.CENTER if c_i == 2 else PP_ALIGN.LEFT,
            )


def build_implementation_results(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "IMPLEMENTATION — TEST RESULTS & LIVE DEMO")

    rows = [
        ("Model Tested", "Test Dataset", "Top-1", "Top-3", "Notes"),
        ("EfficientNet-B0", "Indian Test (173 images)", "63.01%", "81.50%", "224x224 baseline model"),
        ("EfficientNet-B2", "Indian Test (173 images)", "63.58%", "84.39%", "Best Indian model (Top-5: 90.75%, Selective: 81.42%)"),
        ("BioCLIP Zero-Shot", "Global Test (174 images, 29 species)", "65.52%", "74.71%", "Covers 2,502 global birds across 7 continents"),
        ("Final Hybrid System", "Indian (173) / Global (174)", "57.8% / 60.9%", "71.1% / 73.6%", "19/19 unit & API tests passed; PDF verified"),
    ]
    tbl_shp = slide.shapes.add_table(len(rows), 5, Inches(0.55), Inches(1.42), Inches(12.23), Inches(2.25))
    tbl = tbl_shp.table
    widths = [2.35, 3.05, 1.45, 1.45, 3.93]
    for i, w in enumerate(widths):
        tbl.columns[i].width = Inches(w)

    for r_i, row in enumerate(rows):
        is_hdr = r_i == 0
        bg = NAVY if is_hdr else (MINT_SOFT if r_i in (2, 4) else (WHITE if r_i % 2 == 1 else LIGHT_CARD))
        for c_i, val in enumerate(row):
            style_cell(
                tbl.cell(r_i, c_i),
                val,
                font_size=12.5 if is_hdr else 11.5,
                bold=is_hdr or c_i == 0,
                color=WHITE if is_hdr else CHARCOAL,
                fill_color=bg,
                align=PP_ALIGN.CENTER if c_i in (2, 3) else PP_ALIGN.LEFT,
            )

    curves_path = os.path.join(BASE_DIR, "reports", "curves_efficientnet_b2.png")
    bio_shot = os.path.join(BASE_DIR, "reports", "screenshots", "bird_vision_ai_biodiversity_charts.png")
    if os.path.exists(curves_path):
        slide.shapes.add_picture(curves_path, Inches(0.55), Inches(3.92), width=Inches(6.60))
    if os.path.exists(bio_shot):
        slide.shapes.add_picture(bio_shot, Inches(7.45), Inches(3.85), height=Inches(2.80))

    cap = slide.shapes.add_textbox(Inches(0.55), Inches(6.68), Inches(12.23), Inches(0.28))
    cp = cap.text_frame.paragraphs[0]
    cp.alignment = PP_ALIGN.CENTER
    cr = cp.add_run()
    cr.text = "Left: EfficientNet-B2 Training & Validation Curves  |  Right: Live Web App Biodiversity Charts (FastAPI + React)"
    cr.font.name = "Calibri"
    cr.font.size = Pt(11.5)
    cr.font.italic = True
    cr.font.color.rgb = MUTED


def build_conclusion_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "CONCLUSION")

    add_card(
        slide,
        0.55,
        1.48,
        6.00,
        5.25,
        "What We Achieved",
        [
            ("All Review 1 Goals Built", "Completed data cleaning, EfficientNet-B2 training, calibration, biodiversity formulas, and a full web app."),
            ("Global Bird Recognition", "Grew from 33 Indian species to 2,502 global bird species spanning Asia, Africa, Europe, Americas, Australia, and Antarctica."),
            ("Honest & Safe Predictions", "Non-bird images are rejected, confidence is calibrated, and uncertain images abstain instead of guessing."),
            ("Ready-to-Share PDF Reports", "Every bird identification creates a clean PDF dossier with the bird photo, facts, and conservation status."),
        ],
        header_fill=NAVY,
        font_size=14,
    )

    add_card(
        slide,
        6.78,
        1.48,
        6.00,
        5.25,
        "Limitations & Future Work",
        [
            ("Current Limitation", "Very similar-looking species across 2,502 birds (like Emperor vs Adelie Penguin) can sometimes split scores below the 50% cutoff."),
            ("Larger Training Dataset", "Add more verified training photos for lookalike shorebirds and parrots."),
            ("Bird Call Audio Support", "Combine bird sound/chirp detection with photos to identify hidden birds in trees."),
            ("Mobile Field App", "Build a lightweight offline mobile version with GPS map tagging for nature surveys."),
        ],
        header_fill=SKY_BLUE,
        font_size=14,
    )


def build_sdg_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "SDG MAPPING")

    sdg_badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(1.48), Inches(2.55), Inches(2.50))
    sdg_badge.adjustments[0] = 0.08
    sdg_badge.fill.solid()
    sdg_badge.fill.fore_color.rgb = RGBColor(0x3F, 0x7E, 0x44)
    sdg_badge.line.fill.background()
    tf = sdg_badge.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p0 = tf.paragraphs[0]
    p0.alignment = PP_ALIGN.CENTER
    r0 = p0.add_run()
    r0.text = "SDG 15"
    r0.font.name = "Calibri"
    r0.font.size = Pt(34)
    r0.font.bold = True
    r0.font.color.rgb = WHITE
    p1 = tf.add_paragraph()
    p1.alignment = PP_ALIGN.CENTER
    p1.space_before = Pt(6)
    r1 = p1.add_run()
    r1.text = "LIFE ON LAND"
    r1.font.name = "Calibri"
    r1.font.size = Pt(18)
    r1.font.bold = True
    r1.font.color.rgb = WHITE
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(8)
    r2 = p2.add_run()
    r2.text = "Target 15.5: Protect habitats and stop biodiversity loss"
    r2.font.name = "Calibri"
    r2.font.size = Pt(11.5)
    r2.font.color.rgb = RGBColor(0xEC, 0xFD, 0xF5)

    add_card(
        slide,
        3.35,
        1.48,
        9.43,
        3.25,
        "How Our Project Directly Supports SDG 15 (Life on Land)",
        [
            ("Easy Bird Monitoring", "Helps students, nature lovers, and researchers quickly identify 2,502 bird species without disturbing wildlife."),
            ("Tracks Biodiversity Automatically", "Turns uploaded photos into Species Richness (S), Shannon (H'), and Simpson (1 - D) diversity metrics to spot habitat changes."),
            ("Highlights Endangered Birds", "Displays IUCN Red List status (e.g., Critically Endangered African Penguin, Endangered Secretarybird, Vulnerable Sarus Crane) in the app and PDF reports."),
        ],
        header_fill=FOREST_ACCENT,
        font_size=14,
    )

    add_card(
        slide,
        0.55,
        4.95,
        12.23,
        1.82,
        "Other Supporting SDG: SDG 4 (Quality Education)",
        [
            ("SDG 4 (Quality Education)", "Provides a free Species Explorer across all 7 continents with Bird of the Day, fun facts, and downloadable study PDFs."),
        ],
        header_fill=NAVY,
        font_size=14,
    )


def build_references_slide(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_and_footer(slide, "REFERENCES (IEEE FORMAT)")

    refs = [
        "[1] J. Feng et al., \"Utilizing deep convolutional neural networks and transfer learning for bird species recognition,\" in Proc. SPIE 13229 (AEMCSE), 2024.",
        "[2] L. Mochurad and S. Svystovych, \"A new efficient classifier for bird classification based on transfer learning,\" J. Eng., vol. 2024, 2024.",
        "[3] Y.-P. Huang and H. Basanta, \"Recognition of endemic bird species using deep learning models,\" IEEE Access, vol. 9, pp. 102975–102984, 2021.",
        "[4] M. Alswaitti et al., \"Effective classification of birds' species based on transfer learning,\" Int. J. Elect. Comput. Eng., vol. 12, no. 4, pp. 4172–4184, 2022.",
        "[5] P. Gavali and J. S. Banu, \"Deep convolutional neural network for automated bird species classification,\" Traitement du Signal, vol. 41, no. 1, 2024.",
        "[6] M. Tan and Q. V. Le, \"EfficientNet: Rethinking model scaling for convolutional neural networks,\" in Proc. Int. Conf. Mach. Learn. (ICML), 2019, pp. 6105–6114.",
        "[7] S. Stevens et al., \"BioCLIP: A vision foundation model for the tree of life,\" in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2024, pp. 19412–19424.",
        "[8] C. E. Shannon, \"A mathematical theory of communication,\" Bell Syst. Tech. J., vol. 27, no. 3, pp. 379–423, Jul. 1948; E. H. Simpson, \"Measurement of diversity,\" Nature, vol. 163, p. 688, 1949.",
        "[9] iNaturalist Research-Grade Aves Taxa Dataset & IUCN Red List of Threatened Species, [Online]. Available: https://www.iucnredlist.org.",
    ]

    tb = slide.shapes.add_textbox(Inches(0.60), Inches(1.42), Inches(12.15), Inches(5.45))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, ref in enumerate(refs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(7)
        p.line_spacing = 1.14
        r = p.add_run()
        r.text = ref
        r.font.name = "Calibri"
        r.font.size = Pt(13)
        r.font.color.rgb = CHARCOAL


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    build_title_slide(prs)
    build_content_slide(prs)
    build_intro_slide(prs)
    build_lit_survey_limitations(prs)
    build_lit_survey_outcome(prs)
    build_problem_objectives(prs)
    build_methodology_slide(prs)
    build_implementation_work_done(prs)
    build_implementation_results(prs)
    build_conclusion_slide(prs)
    build_sdg_slide(prs)
    build_references_slide(prs)

    prs.save(OUT_PPTX)
    shutil.copy(OUT_PPTX, DL_PPTX)
    print(f"Saved {len(prs.slides)}-slide polished PPTX to:\n  - {OUT_PPTX}\n  - {DL_PPTX}")


if __name__ == "__main__":
    main()
