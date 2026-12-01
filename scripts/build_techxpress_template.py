"""Generate the blank editable TechXpress Hackathon PowerPoint template."""
import math
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "output"
ASSET_DIR = OUT_DIR / "assets"
PREVIEW_DIR = OUT_DIR / "slide_previews"

# Brand Palette
BLUE_LIGHT = (16, 108, 232)
BLUE_DARK = (5, 72, 184)
YELLOW = (255, 223, 24)
PURPLE = (75, 21, 109)
PURPLE_RGB = RGBColor(75, 21, 109)
YELLOW_RGB = RGBColor(255, 223, 24)
WHITE_RGB = RGBColor(255, 255, 255)
GRAY_RGB = RGBColor(75, 85, 99)
CREAM_RGB = RGBColor(255, 253, 240)
DARK_INK = (26, 15, 46)


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\impact.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def draw_sunburst_bg(is_title: bool, out_path: Path) -> None:
    w, h = 1920, 1080
    img = Image.new("RGBA", (w, h), BLUE_LIGHT + (255,))
    draw = ImageDraw.Draw(img)

    # Radial comic rays
    cx, cy = int(w * 0.52), int(h * 0.52)
    num_rays = 28
    radius = 2400
    for i in range(num_rays):
        if i % 2 == 0:
            a1 = (2 * math.pi * i) / num_rays
            a2 = (2 * math.pi * (i + 1)) / num_rays
            p1 = (cx + radius * math.cos(a1), cy + radius * math.sin(a1))
            p2 = (cx + radius * math.cos(a2), cy + radius * math.sin(a2))
            draw.polygon([(cx, cy), p1, p2], fill=BLUE_DARK + (255,))

    # Comic halftone dots (top-left)
    for row in range(18):
        for col in range(26):
            x = 18 + col * 24
            y = 14 + row * 22
            fade = max(0.0, 1.0 - (col / 24.0) * 0.7 - (row / 18.0) * 0.6)
            r = int(5.5 * fade)
            if r >= 1:
                alpha = int(130 * fade)
                draw.ellipse([x - r, y - r, x + r, y + r], fill=(210, 232, 255, alpha))

    # Halftone dots (bottom-left on title, bottom-right on content)
    if is_title:
        for row in range(16):
            for col in range(16):
                x = 16 + col * 24
                y = h - 16 - row * 22
                fade = max(0.0, 1.0 - (col / 15.0) * 0.75 - (row / 15.0) * 0.65)
                r = int(5.5 * fade)
                if r >= 1:
                    draw.ellipse([x - r, y - r, x + r, y + r], fill=(210, 232, 255, int(135 * fade)))
    else:
        for row in range(16):
            for col in range(18):
                x = w - 16 - col * 24
                y = h - 16 - row * 22
                fade = max(0.0, 1.0 - (col / 17.0) * 0.75 - (row / 15.0) * 0.65)
                r = int(5.5 * fade)
                if r >= 1:
                    draw.ellipse([x - r, y - r, x + r, y + r], fill=(210, 232, 255, int(135 * fade)))

    # Diagonal yellow lightning streak (top-left)
    streak_tl = [(0, 255), (170, 175), (240, 215), (620, 0)]
    draw.line(streak_tl, fill=DARK_INK + (255,), width=24, joint="curve")
    draw.line(streak_tl, fill=YELLOW + (255,), width=14, joint="curve")

    if is_title:
        # Top-right diagonal streak
        streak_tr = [(1510, 270), (1920, 50)]
        draw.line(streak_tr, fill=DARK_INK + (255,), width=22)
        draw.line(streak_tr, fill=YELLOW + (255,), width=12)

        # Bottom-right teal starburst
        scx, scy = w - 110, h - 125
        pts = []
        for i in range(20):
            ang = math.pi * i / 10.0
            rad = 68 if i % 2 == 0 else 36
            pts.append((scx + rad * math.cos(ang), scy + rad * math.sin(ang)))
        draw.polygon(pts, fill=(45, 212, 191, 255), outline=DARK_INK + (255,), width=4)
    else:
        # Bottom-right diagonal streak
        streak_br1 = [(1790, 825), (1920, 745)]
        draw.line(streak_br1, fill=DARK_INK + (255,), width=22)
        draw.line(streak_br1, fill=YELLOW + (255,), width=12)
        streak_br2 = [(1370, 1080), (1440, 995)]
        draw.line(streak_br2, fill=DARK_INK + (255,), width=22)
        draw.line(streak_br2, fill=YELLOW + (255,), width=12)

    img.convert("RGB").save(out_path, "PNG")


def draw_soa_logo(out_path: Path) -> None:
    size = 420
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Outer red ring & white inner circle
    draw.ellipse([12, 12, size - 12, size - 12], fill=(214, 31, 44, 255), outline=(255, 255, 255, 255), width=6)
    draw.ellipse([72, 72, size - 72, size - 72], fill=(255, 255, 255, 255))

    # Green inverted triangle & eye motif inside
    tri = [(108, 128), (312, 128), (210, 312)]
    draw.polygon(tri, fill=(22, 155, 72, 255))
    draw.ellipse([148, 154, 272, 214], fill=(255, 255, 255, 255), outline=(214, 31, 44, 255), width=5)
    draw.ellipse([194, 166, 226, 200], fill=(22, 155, 72, 255))

    # Circular text hint (top & bottom arc labels)
    font_sm = _load_font(22, bold=True)
    draw.text((cx, 38), "SIKSHA 'O' ANUSANDHAN", fill=(255, 255, 255, 255), font=font_sm, anchor="mm")
    draw.text((cx, size - 40), "DEEMED TO BE UNIVERSITY", fill=(255, 255, 255, 255), font=font_sm, anchor="mm")

    img.save(out_path, "PNG")


def draw_techxpress_logo(out_path: Path) -> None:
    w, h = 680, 340
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Stylized bullet train body behind text
    train_pts = [(190, 225), (410, 75), (615, 75), (645, 130), (590, 225)]
    draw.polygon(train_pts, fill=(248, 250, 252, 255), outline=DARK_INK + (255,), width=7)
    # Train speed stripes (magenta/orange/cyan)
    draw.polygon([(250, 195), (430, 105), (545, 105), (520, 145), (295, 210)], fill=(236, 72, 153, 255))
    draw.polygon([(295, 210), (520, 145), (585, 145), (565, 185), (335, 218)], fill=(6, 182, 212, 255))
    # Windshield
    draw.polygon([(535, 86), (605, 86), (625, 122), (555, 122)], fill=(30, 41, 59, 255))

    # Bold comic TECH / XPRESS lettering
    f_big = _load_font(92, bold=True)
    f_x = _load_font(104, bold=True)
    f_sub = _load_font(28, bold=True)

    # TECH (white with dark outline)
    for dx, dy in [(-5, 0), (5, 0), (0, -5), (0, 5), (6, 6)]:
        draw.text((135 + dx, 48 + dy), "TECH", fill=DARK_INK + (255,), font=f_big)
    draw.text((135, 48), "TECH", fill=(255, 255, 255, 255), font=f_big)

    # X (yellow/orange) + PRESS (white)
    for dx, dy in [(-5, 0), (5, 0), (0, -5), (0, 5), (6, 6)]:
        draw.text((62 + dx, 124 + dy), "X", fill=DARK_INK + (255,), font=f_x)
        draw.text((132 + dx, 132 + dy), "PRESS", fill=DARK_INK + (255,), font=f_big)
    draw.text((62, 124), "X", fill=YELLOW + (255,), font=f_x)
    draw.text((132, 132), "PRESS", fill=(255, 255, 255, 255), font=f_big)

    # <HACKATHON> yellow ribbon
    draw.rounded_rectangle([128, 240, 540, 290], radius=14, fill=YELLOW + (255,), outline=DARK_INK + (255,), width=5)
    draw.text((334, 265), "< HACKATHON >", fill=DARK_INK + (255,), font=f_sub, anchor="mm")

    img.save(out_path, "PNG")


def draw_code_starburst(out_path: Path) -> None:
    size = 760
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Purple shadow starburst
    pts_shadow = []
    pts_main = []
    spikes = 16
    for i in range(spikes * 2):
        ang = math.pi * i / spikes
        rad = 335 if i % 2 == 0 else 255
        pts_shadow.append((cx + 16 + rad * math.cos(ang), cy + 16 + rad * math.sin(ang)))
        pts_main.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))

    draw.polygon(pts_shadow, fill=PURPLE + (255,))
    draw.polygon(pts_main, fill=YELLOW + (255,), outline=(255, 255, 255, 255), width=10)

    # Subtle halftone inside starburst
    for r_idx in range(-7, 8):
        for c_idx in range(-7, 8):
            if r_idx * r_idx + c_idx * c_idx <= 44:
                x = cx + c_idx * 28
                y = cy + r_idx * 28
                draw.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 242, 130, 175))

    # Bold "/>" code symbol
    f_code = _load_font(230, bold=True)
    draw.text((cx + 42, cy + 12), "/>", fill=PURPLE + (255,), font=f_code, anchor="mm")
    draw.text((cx + 30, cy), "/>", fill=(255, 255, 255, 255), font=f_code, anchor="mm")

    img.save(out_path, "PNG")


def draw_bolt_starburst(out_path: Path) -> None:
    size = 360
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2 + 12

    pts = []
    for i in range(18):
        ang = math.pi * i / 9.0
        rad = 135 if i % 2 == 0 else 78
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=YELLOW + (255,), outline=PURPLE + (255,), width=6)

    bolt = [(130, 32), (200, 32), (175, 130), (225, 130), (140, 265), (165, 165), (115, 165)]
    draw.polygon(bolt, fill=YELLOW + (255,), outline=PURPLE + (255,), width=7)

    img.save(out_path, "PNG")


def add_shadowed_panel(slide, left: float, top: float, width: float, height: float) -> None:
    shadow = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(left + 0.14),
        Inches(top + 0.14),
        Inches(width),
        Inches(height),
    )
    shadow.fill.solid()
    shadow.fill.fore_color.rgb = PURPLE_RGB
    shadow.line.fill.background()

    panel = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    panel.fill.solid()
    panel.fill.fore_color.rgb = WHITE_RGB
    panel.line.color.rgb = PURPLE_RGB
    panel.line.width = Pt(4.5)


def add_title_banner(slide, title_text: str) -> None:
    # Skewed yellow parallelogram banner with purple drop shadow & white border
    sh = slide.shapes.add_shape(
        MSO_SHAPE.PARALLELOGRAM,
        Inches(2.38),
        Inches(0.36),
        Inches(9.25),
        Inches(1.36),
    )
    sh.adjustments[0] = 0.08
    sh.fill.solid()
    sh.fill.fore_color.rgb = PURPLE_RGB
    sh.line.fill.background()

    banner = slide.shapes.add_shape(
        MSO_SHAPE.PARALLELOGRAM,
        Inches(2.24),
        Inches(0.24),
        Inches(9.25),
        Inches(1.36),
    )
    banner.adjustments[0] = 0.08
    banner.fill.solid()
    banner.fill.fore_color.rgb = YELLOW_RGB
    banner.line.color.rgb = WHITE_RGB
    banner.line.width = Pt(4)

    tb = slide.shapes.add_textbox(Inches(2.4), Inches(0.32), Inches(8.95), Inches(1.2))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = title_text
    r.font.name = "Impact"
    r.font.size = Pt(40)
    r.font.bold = True
    r.font.color.rgb = PURPLE_RGB


def add_footer_note(slide) -> None:
    tb = slide.shapes.add_textbox(Inches(9.1), Inches(6.50), Inches(3.2), Inches(0.3))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = "*use this template with your own ideas on topic"
    r.font.name = "Segoe UI"
    r.font.size = Pt(9.5)
    r.font.bold = True
    r.font.color.rgb = PURPLE_RGB


def add_sections(slide, sections: list[tuple[str, str]], top_start: float = 2.55, gap: float = 1.48) -> None:
    for idx, (heading, body) in enumerate(sections):
        y = top_start + idx * gap
        tb = slide.shapes.add_textbox(Inches(1.05), Inches(y), Inches(11.1), Inches(1.25))
        tf = tb.text_frame
        tf.word_wrap = True

        p1 = tf.paragraphs[0]
        p1.space_after = Pt(6)
        r1 = p1.add_run()
        r1.text = heading
        r1.font.name = "Impact"
        r1.font.size = Pt(24)
        r1.font.bold = True
        r1.font.color.rgb = PURPLE_RGB

        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = body
        r2.font.name = "Segoe UI"
        r2.font.size = Pt(16)
        r2.font.color.rgb = GRAY_RGB


def add_dashed_box(
    slide, left: float, top: float, width: float, height: float, heading: str | None = None, body: str | None = None, center_body: bool = False
) -> None:
    box = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    box.fill.solid()
    box.fill.fore_color.rgb = CREAM_RGB
    box.line.color.rgb = PURPLE_RGB
    box.line.width = Pt(2)
    box.line.dash_style = MSO_LINE_DASH_STYLE.DASH

    tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.14), Inches(width - 0.4), Inches(height - 0.28))
    tf = tb.text_frame
    tf.word_wrap = True

    if heading:
        p1 = tf.paragraphs[0]
        p1.space_after = Pt(6)
        r1 = p1.add_run()
        r1.text = heading
        r1.font.name = "Impact"
        r1.font.size = Pt(22)
        r1.font.bold = True
        r1.font.color.rgb = PURPLE_RGB
        p2 = tf.add_paragraph()
    else:
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p2 = tf.paragraphs[0]

    if body:
        if center_body:
            p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run()
        r2.text = body
        r2.font.name = "Segoe UI"
        r2.font.size = Pt(15)
        r2.font.bold = center_body
        r2.font.color.rgb = PURPLE_RGB if center_body else GRAY_RGB


def build_presentation() -> Path:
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

    # Main Title "TECHXPRESS HACKATHON"
    tb_title = s1.shapes.add_textbox(Inches(2.5), Inches(0.45), Inches(8.1), Inches(0.95))
    tf_t = tb_title.text_frame
    p_t = tf_t.paragraphs[0]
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

    meta_tb = s1.shapes.add_textbox(Inches(1.0), Inches(3.25), Inches(8.4), Inches(2.9))
    tf_m = meta_tb.text_frame
    tf_m.word_wrap = True
    meta_rows = [
        ("Team Name: ", "Your team name"),
        ("PS Category: ", "e.g. AI & Human Well-Being"),
        ("Problem Statement: ", "PS ID / title of the problem"),
        ("Team Members: ", "Leader name, Member 2, Member 3, Member 4"),
        ("College Name: ", "Your college / university"),
    ]
    for idx, (label, placeholder) in enumerate(meta_rows):
        p = tf_m.paragraphs[0] if idx == 0 else tf_m.add_paragraph()
        p.space_after = Pt(10)
        rl = p.add_run()
        rl.text = label
        rl.font.name = "Impact"
        rl.font.size = Pt(21)
        rl.font.bold = True
        rl.font.color.rgb = PURPLE_RGB

        rp = p.add_run()
        rp.text = placeholder
        rp.font.name = "Segoe UI"
        rp.font.size = Pt(19)
        rp.font.color.rgb = GRAY_RGB

    # --- SLIDES 2–7: STANDARD CONTENT SLIDES ---
    standard_slides = [
        (
            "PROJECT OVERVIEW",
            [
                ("Proposed Solution", "Explain your solution in detail – what it is and how it works."),
                ("How It Addresses the Problem", "Connect each part of your solution to the pain points in the problem statement."),
                ("Innovation & Uniqueness", "What makes your idea different from existing solutions?"),
            ],
            1.42,
        ),
        (
            "TECHNICAL APPROACH",
            [
                ("Technologies to Be Used", "Programming languages, frameworks, libraries, APIs, hardware, cloud services."),
                ("Methodology & Implementation Process", "Step-by-step plan of how you will build it."),
                ("Architecture / Flow", "Add flowcharts, architecture diagrams, images or a working prototype screenshot."),
            ],
            1.42,
        ),
        (
            "FEASIBILITY AND VIABILITY",
            [
                ("Feasibility Analysis", "Can this be built and deployed? Consider time, cost, skills and data available."),
                ("Potential Challenges & Risks", "Technical, financial, adoption or regulatory risks you foresee."),
                ("Strategies to Overcome Them", "How you plan to reduce or handle each risk."),
            ],
            1.42,
        ),
        (
            "IMPACT AND BENEFITS",
            [
                ("Impact on Target Audience", "Who benefits, how many people, and how their lives or work improve."),
                ("Benefits of the Solution", "Social, economic, environmental and other benefits – use numbers where possible."),
            ],
            1.75,
        ),
        (
            "RESEARCH AND RESOURCES",
            [
                ("References & Research Work", "Research papers, articles, datasets, surveys or existing products you studied."),
                ("Links", "Add links (GitHub repo, dataset, demo video, reference sites)."),
            ],
            1.75,
        ),
        (
            "WHAT'S NEXT?",
            [
                ("Expanding the Project", "How can this project grow? New features, users, regions or platforms."),
                ("Business Expansion", "Give details on scaling it into a product or startup – partnerships, funding, roadmap."),
            ],
            1.75,
        ),
    ]

    for title, secs, gap in standard_slides:
        s = prs.slides.add_slide(blank_layout)
        s.shapes.add_picture(str(bg_content), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
        s.shapes.add_picture(str(tx_logo), Inches(0.28), Inches(0.32), width=Inches(1.85))
        s.shapes.add_picture(str(bolt_star), Inches(11.65), Inches(0.28), width=Inches(1.35))
        add_title_banner(s, title)
        add_shadowed_panel(s, 0.65, 2.30, 11.75, 4.65)
        add_sections(s, secs, top_start=2.55, gap=gap)
        add_footer_note(s)

    # --- SLIDE 8: PROTOTYPE / MODEL (OPTIONAL) ---
    s8 = prs.slides.add_slide(blank_layout)
    s8.shapes.add_picture(str(bg_content), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
    s8.shapes.add_picture(str(tx_logo), Inches(0.28), Inches(0.32), width=Inches(1.85))
    s8.shapes.add_picture(str(bolt_star), Inches(11.65), Inches(0.28), width=Inches(1.35))
    add_title_banner(s8, "PROTOTYPE / MODEL (OPTIONAL)")
    add_shadowed_panel(s8, 0.65, 2.30, 11.75, 4.65)

    for idx, (heading, body) in enumerate([
        ("What We Built", "Short description of your prototype, model or demo."),
        ("Key Features", "List 2–3 features that work today."),
        ("Demo / Repo Link", "Paste your link here"),
    ]):
        tb = s8.shapes.add_textbox(Inches(1.05), Inches(2.55 + idx * 1.32), Inches(5.3), Inches(1.15))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.space_after = Pt(5)
        r1 = p1.add_run()
        r1.text = heading
        r1.font.name = "Impact"
        r1.font.size = Pt(23)
        r1.font.bold = True
        r1.font.color.rgb = PURPLE_RGB

        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = body
        r2.font.name = "Segoe UI"
        r2.font.size = Pt(15)
        r2.font.color.rgb = GRAY_RGB

    add_dashed_box(
        s8,
        left=6.55,
        top=2.62,
        width=5.48,
        height=3.68,
        body="Insert screenshots, UI mock-ups or model images\nhere",
        center_body=True,
    )
    add_footer_note(s8)

    # --- SLIDE 9: BUSINESS MODEL (OPTIONAL) ---
    s9 = prs.slides.add_slide(blank_layout)
    s9.shapes.add_picture(str(bg_content), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
    s9.shapes.add_picture(str(tx_logo), Inches(0.28), Inches(0.32), width=Inches(1.85))
    s9.shapes.add_picture(str(bolt_star), Inches(11.65), Inches(0.28), width=Inches(1.35))
    add_title_banner(s9, "BUSINESS MODEL (OPTIONAL)")
    add_shadowed_panel(s9, 0.65, 2.30, 11.75, 4.65)

    add_dashed_box(s9, 0.98, 2.60, 5.40, 1.68, "Target Customers", "Who will pay for or use this?")
    add_dashed_box(s9, 6.65, 2.60, 5.40, 1.68, "Value Proposition", "Why will they choose you?")
    add_dashed_box(s9, 0.98, 4.52, 5.40, 1.68, "Revenue Streams", "Subscriptions, ads, licensing, B2B/B2G, etc.")
    add_dashed_box(s9, 6.65, 4.52, 5.40, 1.68, "Costs & Go-to-Market", "Major costs and how you will reach users.")
    add_footer_note(s9)

    pptx_path = OUT_DIR / "TechXpress_Editable_Template.pptx"
    prs.save(str(pptx_path))
    print(f"Saved editable PPTX: {pptx_path}")
    return pptx_path


if __name__ == "__main__":
    build_presentation()
