"""
Mock Exam PDF Generator — Cambridge Cover + Question Images
============================================================
Page 1  : Cambridge O Level style cover (drawn pixel-perfect from HTML spec)
Page 2+ : Questions — "Question N" label + full image, never split across pages

All HTML coordinates are already in PDF points (612×792), so they map
directly to ReportLab canvas calls.  ReportLab y-axis is bottom-up, so
every  top=T  from the HTML becomes  y = PAGE_H - T  on the canvas.

Usage
─────
    pip install reportlab pillow
    python generate_exam_pdf.py  →  mock_exam.pdf
"""

import io
from pathlib import Path

from PIL import Image as PILImage

from reportlab.lib.pagesizes import letter   # 612 × 792 pt — matches HTML
from reportlab.lib.units import cm
from reportlab.lib import colors, styles
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, Image, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether,
)

from util.backup import save_exam_to_db

# ─────────────────────────────────────────────────────────────
# PAGE DIMENSIONS  (letter = 612 × 792 pt, same as HTML spec)
# ─────────────────────────────────────────────────────────────
PAGE_W, PAGE_H = letter   # 612, 792

# Helper: convert HTML top → ReportLab y (bottom-up)
def Y(top): return PAGE_H - top

# Question-page layout
# Cover uses x=102.2…509.8 (wide margins by Cambridge spec).
# Question pages use tighter margins to maximise image space.
Q_SIDE    = 36             # pt left & right margin on question pages (~0.5 in)
Q_L       = Q_SIDE
Q_R       = PAGE_W - Q_SIDE
Q_CONTENT = Q_R - Q_L      # ~540 pt  — total content width

# Two-column layout
#   Col 1: question number label  (15 pt wide)
#   Col 2: question images        (remainder)
Q_NUM_W   = 50             # pt — narrow left column for "Q N"
Q_IMG_W   = Q_CONTENT - Q_NUM_W   # wide right column for images
IMG_W     = Q_IMG_W        # images fill the image column

# Frame boundaries — body text lives between the header rule (top=50)
# and the footer rule (top=736).  Leave 8 pt breathing room each side.
FRAME_X = Q_L
FRAME_Y = PAGE_H - 736 + 4           # bottom of frame (RL coords)
FRAME_W = Q_CONTENT
FRAME_H = 736 - 50 - 12             # ~674 pt of usable body height


# ─────────────────────────────────────────────────────────────
# ▶  PLUG YOUR API HERE
# ─────────────────────────────────────────────────────────────
def load_exam_data() -> tuple[dict, list[dict]]:
    """
    Returns (exam_meta, questions).

    exam_meta keys used on question pages:
        title, subject, grade, duration, total_marks

    question:  { "id": int, "image_path": str }

    ── Replace body with your API call ──────────────────────────
        import requests
        r = requests.get("https://your-api/mock-exam/42")
        d = r.json()
        return d["exam"], d["questions"]
    """
    exam = {
        "title":       "Cambridge O Level",
        "subject":     "COMPUTER SCIENCE",
        "paper":       "Paper 2 Algorithms, Programming and Logic",
        "code":        "2210/22",
        "session":     "May/June 2025",
        "duration":    "1 hour 45 minutes",
        "total_marks": 75,
        "total_pages": 16,
        "doc_ref":     "DC (EV) 366876/2",
        "copyright":   "© UCLES 2025",
        "instructions": [
            ("Answer <b>all</b> questions.",),
            ("Use a black or dark blue pen. You may use an HB pencil for any diagrams or graphs.",),
            ("Write your name, centre number and candidate number in the boxes at the top of the page.",),
            ("Write your answer to each question in the space provided.",),
            ("Do <b>not</b> use an erasable pen or correction fluid.",),
            ("Do <b>not</b> write on any bar codes.",),
            ("Calculators must <b>not</b> be used in this paper.",),
        ],
        "information": [
            ("The total mark for this paper is 75.",),
            ("The number of marks for each question or part question is shown in brackets [\u2009].",),
            ("No marks will be awarded for using brand names of software packages or hardware.",),
        ],
    }

    BASE = "/home/claude/exam_images"
    questions = [
        {"id": 1, "image_path": [f"{BASE}/q1_part{i}.png" for i in range(1,5)]},
        {"id": 2, "image_path": [f"{BASE}/q2_part{i}.png" for i in range(1,5)]},
        {"id": 3, "image_path": [f"{BASE}/q3_part{i}.png" for i in range(1,5)]},
        {"id": 4, "image_path": [f"{BASE}/q4_part{i}.png" for i in range(1,5)]},
    ]
    return exam, questions


# ─────────────────────────────────────────────────────────────
# COVER PAGE  — drawn entirely on the canvas, pixel-perfect
# All x / top values come directly from the HTML comments.
# ─────────────────────────────────────────────────────────────
def draw_cover(canvas, exam_info, generate_solution):
    """Called via onPage for page 1."""
    canvas.saveState()

    def txt(x, top, text, size, bold=False, align="left"):
        canvas.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        y = Y(top)
        if align == "center":
            canvas.drawCentredString(x, y, text)
        elif align == "right":
            canvas.drawRightString(x, y, text)
        else:
            canvas.drawString(x, y, text)

    def line(x1, top1, x2, top2, width=0.5):
        canvas.setLineWidth(width)
        canvas.setStrokeColor(colors.black)
        canvas.line(x1, Y(top1), x2, Y(top2))

    def rect(x, top, w, h, fill=False):
        canvas.setLineWidth(0.5)
        canvas.setStrokeColor(colors.black)
        if fill:
            canvas.setFillColor(colors.black)
            canvas.rect(x, Y(top + h), w, h, fill=1, stroke=0)
            canvas.setFillColor(colors.black)
        else:
            canvas.rect(x, Y(top + h), w, h, fill=0, stroke=1)

    def vline(x, top, h):
        canvas.setLineWidth(0.5)
        canvas.setStrokeColor(colors.black)
        canvas.line(x, Y(top), x, Y(top + h))

    # ── "Cambridge O Level" ──────────────────────────────────────────────
    txt(102.2, 128.7 + 15.22, "Cambridge O Level", 15.22, bold=True)


    # ── Paper / session / duration ────────────────────────────────────────
    txt(102.2, 160.2 + 8.46, "{} - {}".format(exam_info.id, exam_info.paper_name),   10, bold=True)
    txt(437.4, 160.1 + 8.46, "{} hour {} minutes".format(exam_info.duration_minutes//60, exam_info.duration_minutes%60) ,8.46, bold=True)

    if generate_solution:
        txt(200, 240 + 15.22, "Mark Scheme", 30.22, bold=True)
    else:
        txt(102, 240 + 15.22, "Exam Date - {}".format(exam_info.exam_date), 15.22, bold=True)
        txt(102, 280 + 15.22, "Start Time - {}".format(exam_info.start_time), 15.22, bold=True)
    # ── INSTRUCTIONS ──────────────────────────────────────────────────────
    txt(102.2, 340.6 + 8.46, "INSTRUCTIONS", 8.46, bold=True)
    instr_tops = [351.6, 362.6, 373.6, 384.6, 395.5, 406.5, 417.5]
    instr_texts_plain = [
        "Answer all questions.",
        "Use a black or dark blue pen. You may use an HB pencil for any diagrams or graphs.",
        "Do not use an erasable pen or correction fluid.",
    ]
    for top, text in zip(instr_tops, instr_texts_plain):
        canvas.setFont("Helvetica", 8.46)
        canvas.drawString(102.2, Y(top + 8.46), "\u25cf")   # bullet
        canvas.drawString(120.2, Y(top + 8.46), text)

    # ── INFORMATION ───────────────────────────────────────────────────────
    txt(102.2, 450.5 + 8.46, "INFORMATION", 8.46, bold=True)
    info_tops  = [461.5, 472.5, 483.5]
    info_texts = [
        f"The total mark for this paper is {exam_info.total_marks}.",
        "The number of marks for each question or part question is shown in brackets [].",
    ]
    for top, text in zip(info_tops, info_texts):
        canvas.setFont("Helvetica", 8.46)
        canvas.drawString(102.2, Y(top + 8.46), "\u25cf")
        canvas.drawString(120.2, Y(top + 8.46), text)

    canvas.restoreState()


# ─────────────────────────────────────────────────────────────
# QUESTION PAGE HEADER / FOOTER  — Cambridge style, matches cover
#
# Same x margins as cover: CAM_L=102.2 … CAM_R=509.8
# Header: thin rule + subject bold left / code right, paper name below
# Footer: thin rule + page number bold right, © + doc_ref small left,
#         "[Turn over" bold bottom-right
# ─────────────────────────────────────────────────────────────

# Cambridge page margins (identical to cover)
CAM_L  = 102.2
CAM_R  = 509.8

# Header positions (top = distance from top of page, in pt)
HDR_RULE      = 50     # horizontal rule y
HDR_TITLE_TOP = 38     # subject / code text top
HDR_PAPER_TOP = HDR_TITLE_TOP + 13  # paper name, one line below

# Footer positions
FTR_RULE  = 736    # horizontal rule y
FTR_ROW1  = 746    # page number + doc_ref row
FTR_ROW2  = 757    # copyright + [Turn over row

# Body content sits between header rule and footer rule
# Update frame to match
Q_FRAME_TOP = HDR_RULE + 8      # a little gap below header rule
Q_FRAME_BOT = FTR_RULE - 4     # a little gap above footer rule


def make_page_fns(exam_info, generate_solution):
    paper     = exam_info.paper_name
    code        = exam_info.id

    def on_page(canvas, doc):
        if doc.page == 1:
            draw_cover(canvas, exam_info, generate_solution)
            return

        canvas.saveState()
        canvas.setFillColor(colors.black)
        canvas.setStrokeColor(colors.black)
        canvas.setLineWidth(0.5)

        # ── Header ──────────────────────────────────────────────────────
        canvas.line(Q_L, Y(HDR_RULE), Q_R, Y(HDR_RULE))

        canvas.setFont("Helvetica-Bold", 8.46)
        # canvas.drawString(Q_L, Y(HDR_TITLE_TOP + 8.46), subject)
        # canvas.drawRightString(Q_R, Y(HDR_TITLE_TOP + 8.46), code)

        canvas.setFont("Helvetica", 8.46)
        canvas.drawString(Q_L, Y(HDR_TITLE_TOP), "{} - {}".format(code, paper))

        # ── Footer ──────────────────────────────────────────────────────
        canvas.line(Q_L, Y(FTR_RULE), Q_R, Y(FTR_RULE))

        # Row 1: page number right, doc_ref left
        canvas.setFont("Helvetica-Bold", 8.46)
        canvas.drawRightString(Q_R, Y(FTR_ROW1 + 8.46), str(doc.page))


        canvas.restoreState()

    return on_page


# ─────────────────────────────────────────────────────────────
# STYLES  (used only on question pages)
# ─────────────────────────────────────────────────────────────
def make_styles():
    s = getSampleStyleSheet()
    s.add(ParagraphStyle("QLabel", fontName="Helvetica-Bold", fontSize=8.46,
                         textColor=colors.black, spaceAfter=2))
    return s


# ─────────────────────────────────────────────────────────────
# IMAGE HELPER
#
# Rules:
#   1. Width  = Q_CONTENT exactly (no shrink, no stretch)
#   2. Height = proportional to width
#   3. If the proportional height exceeds FRAME_H (one full page of
#      body space), scale DOWN so it fits within one page.
#      This is the ONLY case where an image is resized — it would
#      be impossible to show it unsplit otherwise.
# ─────────────────────────────────────────────────────────────
def image_flowable(path: str):
    try:
        pil = PILImage.open(path).convert("RGB")
    except Exception as e:
        print(f"  [WARN] Cannot open '{path}': {e}")
        return None

    px_w, px_h = pil.size

    # Step 1: fix width to image column width, height proportional
    display_w = Q_IMG_W
    display_h = Q_IMG_W * (px_h / px_w)

    # Step 2: if taller than one page of body, scale down to fit
    # (the ONLY resize that ever happens — guarantees no splitting)
    if display_h > FRAME_H:
        scale     = FRAME_H / display_h
        display_w = display_w * scale
        display_h = FRAME_H

    buf = io.BytesIO()
    pil.save(buf, format="PNG")
    buf.seek(0)
    return Image(buf, width=display_w, height=display_h)


# ─────────────────────────────────────────────────────────────
# QUESTION BLOCK
#
# Guarantees:
#   • No image is ever split across pages
#   • No image is shrunk (except the rare case it exceeds one
#     full page height — physically impossible to avoid otherwise)
#   • "Question N" label is always on the same page as its first image
#
# How:
#   • image_flowable() ensures every image fits within FRAME_H
#   • KeepTogether([label, rule, img]) / KeepTogether([img]) treats
#     each image as an atomic unit — Platypus pushes the whole unit
#     to the next page rather than splitting it
# ─────────────────────────────────────────────────────────────
def make_img_table(img, include_num_col=False, num_label=""):
    """
    Wrap image in a two-column Table:
      Col 1 (Q_NUM_W):  question number — only shown when include_num_col=True
      Col 2 (Q_IMG_W):  the image

    For subsequent images (include_num_col=False) col 1 is blank,
    keeping the image aligned under the first image.
    """
    num_cell = Paragraph(
        f"<b>{num_label}</b>",
        ParagraphStyle("qnum", fontName="Helvetica-Bold",
                       fontSize=10, leading=10)
    ) if include_num_col else ""

    t = Table([[num_cell, img]],
              colWidths=[Q_NUM_W, Q_IMG_W])
    t.setStyle(TableStyle([
        ("ALIGN",        (0,0), (0,0),  "LEFT"),
        ("ALIGN",        (1,0), (1,0),  "LEFT"),
        ("VALIGN",       (0,0), (-1,-1),"TOP"),
        ("TOPPADDING",   (0,0), (-1,-1), 0),
        ("BOTTOMPADDING",(0,0), (-1,-1), 0),
        ("LEFTPADDING",  (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 0),
    ]))
    return t


def build_question(q: dict, styles) -> list:
    # Accept a single path string or a list of paths
    paths = q[1]

    imgs = []
    for path in paths:
        img = image_flowable(path)
        if img:
            imgs.append(img)

    if not imgs:
        return [Paragraph(
            f"<i>[No images found for Question {q[0]}]</i>",
            styles["Normal"]), Spacer(1, 10)]

    flowables = []

    # First image: question number appears in left column, image in right column.
    # The number label is kept together with the first image so it is never
    # orphaned at the bottom of a page without its image.
    flowables.append(KeepTogether([
        make_img_table(imgs[0], include_num_col=True, num_label=str(q[0]))
    ]))

    # Subsequent images: left column is blank (keeps image right-column alignment)
    for img in imgs[1:]:
        flowables.append(KeepTogether([make_img_table(img, include_num_col=False)]))

    flowables.append(Spacer(1, 14))
    return flowables


def build_ms_question(q: dict, styles) -> list:
    # Accept a single path string or a list of paths
    questions_info_list = q[1]
    # global Q_NUM_W
    # Q_NUM_W = 100
    # Q_IMG_W   = Q_CONTENT - Q_NUM_W   # wide right column for images
    # IMG_W     = Q_IMG_W

    imgs = []
    for question_info in questions_info_list:
        img = image_flowable(question_info[1])
        elements = [img]
        if questions_info_list[-1][0] == question_info[0]:
            path = Path(question_info[1])
            caption_style = styles["Normal"].clone("caption")
            caption_style.fontSize = 9
            caption_style.textColor = colors.grey
            caption_style.alignment = 2  # 2 = right align
            exam_id = path.parents[1].name
            year = "20{}".format(exam_id[5:7])
            session = "Summer" if exam_id[7] == 1 else "Winter"
            caption = Paragraph("<i>Paper {} - Q {}: {} {} Variant {}</i>".format( exam_id[4] ,path.parents[0].name, year, session, exam_id[8]), caption_style)
            elements.append(caption)
        if img:
            imgs.append((question_info[0], question_info[1], elements))

    if not imgs:
        return [Paragraph(
            f"<i>[No images found for Question {q[0]}]</i>",
            styles["Normal"]), Spacer(1, 10)]

    flowables = []

    # Subsequent images: left column is blank (keeps image right-column alignment)
    for img in imgs:
        # print(img[0], img[1], img[2])
        flowables.append(KeepTogether([
            make_img_table(img[2], include_num_col=True, num_label=str(img[0]))
        ]))

    flowables.append(Spacer(1, 14))
    return flowables


# ─────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────
def generate_exam_pdf(exam_info,  questions, output_path, generate_solution):
    styles  = make_styles()
    on_page = make_page_fns(exam_info, generate_solution)

    doc = BaseDocTemplate(
        output_path,
        pagesize     = letter,
        leftMargin   = Q_L,
        rightMargin  = PAGE_W - Q_R,
        topMargin    = PAGE_H - FRAME_Y - FRAME_H,
        bottomMargin = FRAME_Y,
        title  = f"{exam_info.paper_name}",
        author = "Exam Generator",
    )
    frame = Frame(FRAME_X, FRAME_Y, FRAME_W, FRAME_H, id="body",
                  leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    doc.addPageTemplates([
        PageTemplate(id="exam", frames=[frame], onPage=on_page)
    ])

    # Page 1: cover is drawn by on_page callback — just emit a blank PageBreak
    story = [PageBreak()]

    # Page 2+: questions
    for q in questions:
        print(f"  Question {q[0]} …")
        story += build_ms_question(q,styles) if generate_solution else build_question(q, styles)

    doc.build(story)
    print(f"\n✅  Saved → {output_path}")


