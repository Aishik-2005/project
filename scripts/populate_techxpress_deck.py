"""Populate the TechXpress Hackathon PPTX template with CivicPredict (Team Code Geass) content."""
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from build_techxpress_template import (
    ASSET_DIR,
    OUT_DIR,
    PREVIEW_DIR,
    PURPLE_RGB,
    WHITE_RGB,
    YELLOW_RGB,
    add_dashed_box,
    add_footer_note,
    add_shadowed_panel,
    add_title_banner,
    draw_bolt_starburst,
    draw_code_starburst,
    draw_soa_logo,
    draw_sunburst_bg,
    draw_techxpress_logo,
)

ROOT = Path(__file__).resolve().parent.parent
BODY_RGB = RGBColor(30, 41, 59)
HERO_IMG = ROOT / "frontend" / "public" / "images" / "civic-hero.jpg"


def add_populated_sections(
    slide,
    sections: list[tuple[str, list[str]]],
    top_start: float = 2.48,
    gap: float = 1.46,
    width: float = 11.1,
) -> None:
    for idx, (heading, bullets) in enumerate(sections):
        y = top_start + idx * gap
        tb = slide.shapes.add_textbox(Inches(1.02), Inches(y), Inches(width), Inches(gap - 0.1))
        tf = tb.text_frame
        tf.word_wrap = True

        p1 = tf.paragraphs[0]
        p1.space_after = Pt(4)
        r1 = p1.add_run()
        r1.text = heading
        r1.font.name = "Impact"
        r1.font.size = Pt(22)
        r1.font.bold = True
        r1.font.color.rgb = PURPLE_RGB

        for b in bullets:
            pb = tf.add_paragraph()
            pb.space_after = Pt(3)
            rb = pb.add_run()
            rb.text = f"• {b}"
            rb.font.name = "Segoe UI"
            rb.font.size = Pt(14)
            rb.font.color.rgb = BODY_RGB


def add_populated_dashed_box(
    slide, left: float, top: float, width: float, height: float, heading: str, bullets: list[str]
) -> None:
    add_dashed_box(slide, left, top, width, height)
    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.12), Inches(width - 0.36), Inches(height - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True

    p1 = tf.paragraphs[0]
    p1.space_after = Pt(4)
    r1 = p1.add_run()
    r1.text = heading
    r1.font.name = "Impact"
    r1.font.size = Pt(20)
    r1.font.bold = True
    r1.font.color.rgb = PURPLE_RGB

    for b in bullets:
        pb = tf.add_paragraph()
        pb.space_after = Pt(2)
        rb = pb.add_run()
        rb.text = f"• {b}"
        rb.font.name = "Segoe UI"
        rb.font.size = Pt(12.5)
        rb.font.color.rgb = BODY_RGB


def build_populated_deck() -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    bg_title = ASSET_DIR / "bg_title.png"
    bg_content = ASSET_DIR / "bg_content.png"
    soa_logo = ASSET_DIR / "soa_logo.png"
    tx_logo = ASSET_DIR / "techxpress_logo.png"
    code_star = ASSET_DIR / "code_starburst.png"
    bolt_star = ASSET_DIR / "bolt_starburst.png"

    draw_sunburst_bg(True, bg_title)
    draw_sunburst_bg(False, bg_content)
    draw_soa_logo(soa_logo)
    draw_techxpress_logo(tx_logo)
    draw_code_starburst(code_star)
    draw_bolt_starburst(bolt_star)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # --- SLIDE 1: TITLE SLIDE ---
    s1 = prs.slides.add_slide(blank_layout)
    s1.shapes.add_picture(str(bg_title), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
    s1.shapes.add_picture(str(soa_logo), Inches(0.32), Inches(0.28), width=Inches(1.38))
    s1.shapes.add_picture(str(tx_logo), Inches(10.85), Inches(0.22), width=Inches(2.2))
    s1.shapes.add_picture(str(code_star), Inches(7.85), Inches(1.75), width=Inches(4.9))

    tb_title = s1.shapes.add_textbox(Inches(2.5), Inches(0.45), Inches(8.1), Inches(0.95))
    p_t = tb_title.text_frame.paragraphs[0]
    p_t.alignment = PP_ALIGN.CENTER
    r_y = p_t.add_run()
    r_y.text = "TECHXPRESS "
    r_y.font.name = "Impact"
    r_y.font.size = Pt(46)
    r_y.font.bold = True
    r_y.font.color.rgb = YELLOW_RGB
    r_w = p_t.add_run()
    r_w.text = "HACKATHON"
    r_w.font.name = "Impact"
    r_w.font.size = Pt(46)
    r_w.font.bold = True
    r_w.font.color.rgb = WHITE_RGB

    add_shadowed_panel(s1, 0.65, 2.40, 9.05, 4.45)

    meta_tb = s1.shapes.add_textbox(Inches(0.98), Inches(2.85), Inches(8.45), Inches(3.65))
    tf_m = meta_tb.text_frame
    tf_m.word_wrap = True
    meta_rows = [
        ("Team Name: ", "Code Geass"),
        ("PS Category: ", "Smart Governance · CivicTech & AI"),
        ("Problem Statement: ", "CivicPredict — Municipal Grievance SLA Breach Predictor & Proactive Escalation System"),
        ("Team Members: ", "Leader & Team Members (Team Code Geass)"),
        ("College Name: ", "Siksha 'O' Anusandhan (SOA) University"),
    ]
    for idx, (label, val) in enumerate(meta_rows):
        p = tf_m.paragraphs[0] if idx == 0 else tf_m.add_paragraph()
        p.space_after = Pt(10)
        rl = p.add_run()
        rl.text = label
        rl.font.name = "Impact"
        rl.font.size = Pt(20)
        rl.font.bold = True
        rl.font.color.rgb = PURPLE_RGB

        rv = p.add_run()
        rv.text = val
        rv.font.name = "Segoe UI"
        rv.font.size = Pt(17.5)
        rv.font.bold = idx == 0
        rv.font.color.rgb = BODY_RGB

    # --- SLIDES 2–7 ---
    slides_data = [
        (
            "PROJECT OVERVIEW",
            [
                (
                    "Proposed Solution",
                    [
                        "CivicPredict is an AI-powered municipal grievance redressal and SLA intelligence platform built for cities like Bhubaneswar.",
                        "Automatically routes complaints to the right department (PHEO, SWM, RD, LIGHT, ENFORCE) and predicts SLA breach risk in real time.",
                    ],
                ),
                (
                    "How It Addresses the Problem",
                    [
                        "Replaces manual complaint triage with TF-IDF + Logistic Regression auto-classification and Random Forest SLA breach scoring.",
                        "Triggers proactive Level 1 (>=75% risk) and Level 2 (overdue) escalations before citizen deadlines slip.",
                    ],
                ),
                (
                    "Innovation & Uniqueness",
                    [
                        "Hybrid NLP + Haversine (<=150m, <=48h) Duplicate Detector, Breach-Lock anti-tampering, and Citizen-Confirmed Closures.",
                        "Bilingual English / हिन्दी Nagrik Seva portal with one-click templates, GPS tagging, and offline draft auto-save.",
                    ],
                ),
            ],
            1.44,
        ),
        (
            "TECHNICAL APPROACH",
            [
                (
                    "Technologies to Be Used",
                    [
                        "Backend: Python 3.11, FastAPI, SQLAlchemy 2.0 (SQLite/PostgreSQL), Scikit-learn, Celery + Redis, Pytest.",
                        "Frontend: Next.js 15 (App Router), TypeScript, Tailwind CSS v4, Recharts, MapLibre GL & Google Maps.",
                    ],
                ),
                (
                    "Methodology & Implementation Process",
                    [
                        "ML models pre-warm at FastAPI startup; SQL bounding-box + 48h pre-filtering speeds up duplicate checks.",
                        "RBAC-secured REST APIs, real-time WebSocket alerts, and 15s TTL analytics caching with mutation invalidation.",
                    ],
                ),
                (
                    "Architecture / Flow",
                    [
                        "Citizen / Officer UI -> FastAPI + RBAC -> ML Pipeline (Auto-Route + SLA Risk + Duplicate Check)",
                        "-> Proactive Escalation Engine & WebSocket -> Ward GIS Intelligence & Immutable Audit Logs.",
                    ],
                ),
            ],
            1.44,
        ),
        (
            "FEASIBILITY AND VIABILITY",
            [
                (
                    "Feasibility Analysis",
                    [
                        "Fully implemented and verified end-to-end (32/32 backend pytest tests passing, 15/15 Next.js pages built).",
                        "Runs on a lightweight open-source stack with local Scikit-learn inference and zero per-call external LLM costs.",
                    ],
                ),
                (
                    "Potential Challenges & Risks",
                    [
                        "Weak mobile connectivity in field wards, duplicate ticket flooding, and premature ticket closures by officers.",
                        "Cold-start ML inference delays and full-table analytics queries under growing grievance volume.",
                    ],
                ),
                (
                    "Strategies to Overcome Them",
                    [
                        "Offline draft auto-save in browser storage, officer-confirmed duplicate linking, and Breach-Lock + Citizen Dispute reopening.",
                        "Startup ML pre-warming, grouped SQL aggregations, and dynamic map lazy-loading (-50% JS bundle on dashboard).",
                    ],
                ),
            ],
            1.44,
        ),
        (
            "IMPACT AND BENEFITS",
            [
                (
                    "Impact on Target Audience",
                    [
                        "Citizens: Submit grievances in under 30 seconds without login, track 4-stage live progress, and confirm ground resolution.",
                        "Municipal Officers & Commissioners: Gain ward-level GIS visibility, prioritized risk queues, and early SLA breach warnings.",
                    ],
                ),
                (
                    "Benefits of the Solution",
                    [
                        "Eliminates department misrouting via ML classification and catches high-risk complaints at >=75% breach probability.",
                        "Cuts redundant field dispatches via <=150m / 48h duplicate clustering and enforces transparent, auditable accountability.",
                    ],
                ),
            ],
            1.88,
        ),
        (
            "RESEARCH AND RESOURCES",
            [
                (
                    "References & Research Work",
                    [
                        "Bhubaneswar Municipal Corporation (BMC) grievance categories, ward GIS coordinates, and statutory SLA windows.",
                        "Scikit-learn TF-IDF Cosine Similarity, Calibrated Random Forest classification, and Haversine geospatial distance.",
                        "Digital India, Swachh Bharat, and Jan Seva accessibility guidelines for bilingual citizen-first portals.",
                    ],
                ),
                (
                    "Links",
                    [
                        "Live Web App: http://localhost:3000  |  Nagrik Seva Portal: http://localhost:3000/citizen",
                        "Officer Console: http://localhost:3000/dashboard  |  API Docs: http://localhost:8000/api/v1/docs",
                    ],
                ),
            ],
            1.95,
        ),
        (
            "WHAT'S NEXT?",
            [
                (
                    "Expanding the Project",
                    [
                        "WhatsApp & SMS push alerts for Level 1 / Level 2 SLA escalations so field engineers respond on the move.",
                        "Compressed mobile photo uploads for visual verification and additional regional languages (Odia, Hindi, English).",
                    ],
                ),
                (
                    "Business Expansion",
                    [
                        "Pilot rollout with Odisha Urban Local Bodies (ULBs) and Smart City SPVs, scaling to multi-city B2G SaaS.",
                        "Production PostgreSQL + Redis cluster deployment with automated SLA compliance reporting for state governments.",
                    ],
                ),
            ],
            1.88,
        ),
    ]

    for title, secs, gap in slides_data:
        s = prs.slides.add_slide(blank_layout)
        s.shapes.add_picture(str(bg_content), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
        s.shapes.add_picture(str(tx_logo), Inches(0.28), Inches(0.32), width=Inches(1.85))
        s.shapes.add_picture(str(bolt_star), Inches(11.65), Inches(0.28), width=Inches(1.35))
        add_title_banner(s, title)
        add_shadowed_panel(s, 0.65, 2.30, 11.75, 4.65)
        add_populated_sections(s, secs, top_start=2.50, gap=gap)
        add_footer_note(s)

    # --- SLIDE 8: PROTOTYPE / MODEL (OPTIONAL) ---
    s8 = prs.slides.add_slide(blank_layout)
    s8.shapes.add_picture(str(bg_content), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
    s8.shapes.add_picture(str(tx_logo), Inches(0.28), Inches(0.32), width=Inches(1.85))
    s8.shapes.add_picture(str(bolt_star), Inches(11.65), Inches(0.28), width=Inches(1.35))
    add_title_banner(s8, "PROTOTYPE / MODEL (OPTIONAL)")
    add_shadowed_panel(s8, 0.65, 2.30, 11.75, 4.65)

    add_populated_sections(
        s8,
        [
            (
                "What We Built",
                [
                    "Full-stack CivicPredict web app with FastAPI + ML backend and Next.js 15 officer & citizen portals.",
                ],
            ),
            (
                "Key Features",
                [
                    "Bilingual Citizen Portal (Quick-Fill, GPS & 4-stage tracker).",
                    "ML Auto-Routing, SLA Risk Predictor & Audit Logs.",
                ],
            ),
            (
                "Demo / Repo Link",
                [
                    "Frontend: http://localhost:3000  |  API: http://localhost:8000/api/v1/docs",
                ],
            ),
        ],
        top_start=2.48,
        gap=1.42,
        width=5.35,
    )

    add_dashed_box(s8, left=6.55, top=2.60, width=5.48, height=3.70)
    if HERO_IMG.exists():
        s8.shapes.add_picture(str(HERO_IMG), Inches(6.72), Inches(2.74), width=Inches(5.14))

    add_footer_note(s8)

    # --- SLIDE 9: BUSINESS MODEL (OPTIONAL) ---
    s9 = prs.slides.add_slide(blank_layout)
    s9.shapes.add_picture(str(bg_content), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
    s9.shapes.add_picture(str(tx_logo), Inches(0.28), Inches(0.32), width=Inches(1.85))
    s9.shapes.add_picture(str(bolt_star), Inches(11.65), Inches(0.28), width=Inches(1.35))
    add_title_banner(s9, "BUSINESS MODEL (OPTIONAL)")
    add_shadowed_panel(s9, 0.65, 2.30, 11.75, 4.65)

    add_populated_dashed_box(
        s9, 0.98, 2.58, 5.40, 1.72, "Target Customers",
        ["Municipal Corporations & Smart City SPVs (B2G).", "Urban Local Bodies (ULBs) & State Urban Departments."],
    )
    add_populated_dashed_box(
        s9, 6.65, 2.58, 5.40, 1.72, "Value Proposition",
        ["Proactive SLA breach prevention before deadlines fail.", "Citizen-verified closures with zero external LLM API cost."],
    )
    add_populated_dashed_box(
        s9, 0.98, 4.50, 5.40, 1.72, "Revenue Streams",
        ["Annual SaaS licensing per municipality / ward tier.", "Custom GIS/ERP integration & managed cloud SLA support."],
    )
    add_populated_dashed_box(
        s9, 6.65, 4.50, 5.40, 1.72, "Costs & Go-to-Market",
        ["Cloud hosting (PostgreSQL, Redis, FastAPI) & GIS tiles.", "Pilot-first GTM via Smart City deployments & gov partnerships."],
    )
    add_footer_note(s9)

    pptx_path = OUT_DIR / "TechXpress_Editable_Template.pptx"
    prs.save(str(pptx_path))
    print(f"Saved populated PPTX: {pptx_path}")
    return pptx_path


if __name__ == "__main__":
    build_populated_deck()
