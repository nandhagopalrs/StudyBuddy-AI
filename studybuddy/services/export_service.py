"""Builds downloadable files: PDF (summary, flashcards, quiz) and PowerPoint slides."""
import io
import re
from xml.sax.saxutils import escape
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer


def _inline(text):
    # The standard PDF font cannot show every language, so unsupported characters become "?".
    text = str(text).encode("cp1252", "replace").decode("cp1252")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(text))


def build_pdf(title, kind, content):
    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=11, leading=16)
    muted = ParagraphStyle("muted", parent=body, textColor=colors.HexColor("#555555"), fontSize=10)
    h1 = ParagraphStyle("h1", parent=styles["Title"], fontSize=20, leading=24)
    h2 = ParagraphStyle("h2", parent=styles["Heading3"], textColor=colors.HexColor("#7a5600"))

    story = [Paragraph(_inline(title), h1), Paragraph("Made with StudyBuddy AI", muted), Spacer(1, 14)]

    if kind == "summary":
        items = []

        def flush():
            if items:
                story.append(ListFlowable([ListItem(Paragraph(_inline(t), body)) for t in items],
                                          bulletType="bullet", leftIndent=16))
                items.clear()

        for line in content.splitlines():
            bullet = re.match(r"^\s*[-*\u2022]\s+(.*)", line)
            heading = re.match(r"^\s*#{1,6}\s+(.*)", line)
            if bullet:
                items.append(bullet.group(1))
                continue
            flush()
            if heading:
                story.append(Paragraph(_inline(heading.group(1)), h2))
            elif line.strip():
                story.append(Paragraph(_inline(line.strip()), body))
        flush()

    elif kind == "flashcards":
        for i, card in enumerate(content, 1):
            story.append(Paragraph(f"<b>Q{i}.</b> {_inline(card['question'])}", body))
            story.append(Paragraph(f"<b>A:</b> {_inline(card['answer'])}", body))
            story.append(Spacer(1, 10))

    else:  # quiz
        for i, q in enumerate(content, 1):
            story.append(Paragraph(f"<b>{i}. {_inline(q['question'])}</b>", body))
            for j, option in enumerate(q["options"]):
                story.append(Paragraph(f"{chr(65 + j)}. {_inline(option)}", body))
            story.append(Paragraph(f"<i>Answer: {chr(65 + q['answer'])}. {_inline(q['explanation'])}</i>", muted))
            story.append(Spacer(1, 10))

    buffer = io.BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=2 * cm, bottomMargin=2 * cm, title=title).build(story)
    return buffer.getvalue()


# ---------- PowerPoint ----------
NAVY = RGBColor(0x0B, 0x0F, 0x17)
YELLOW = RGBColor(0xF5, 0xC4, 0x51)
LIGHT = RGBColor(0xE9, 0xED, 0xF5)
MUTED = RGBColor(0x93, 0xA0, 0xB8)


def build_pptx(title, slides):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    def new_slide():
        slide = prs.slides.add_slide(blank)
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = NAVY
        return slide

    def bar(slide, x, y, w, h):
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shape.fill.solid()
        shape.fill.fore_color.rgb = YELLOW
        shape.line.fill.background()

    def add_text(slide, x, y, w, h, lines, size, color, bold=False, gap=0):
        frame = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
        frame.word_wrap = True
        for i, line in enumerate(lines):
            para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            run = para.add_run()
            run.text = line
            run.font.size, run.font.bold, run.font.name = Pt(size), bold, "Calibri"
            run.font.color.rgb = color
            para.space_after = Pt(gap)

    first = new_slide()
    bar(first, 0.8, 2.5, 0.12, 2.0)
    add_text(first, 1.2, 2.4, 11, 2.2, [title[:90]], 40, LIGHT, bold=True)
    add_text(first, 1.2, 4.6, 11, 0.8, ["Study slides made with StudyBuddy AI"], 20, MUTED)

    for number, item in enumerate(slides, 2):
        slide = new_slide()
        bar(slide, 0.8, 0.8, 0.12, 0.9)
        add_text(slide, 1.2, 0.75, 11.3, 1.1, [item["title"][:90]], 32, LIGHT, bold=True)
        add_text(slide, 1.2, 2.1, 11, 4.6, ["\u2022  " + b[:160] for b in item["bullets"]], 22, LIGHT, gap=12)
        add_text(slide, 12.0, 6.9, 1, 0.4, [str(number)], 12, MUTED)

    buffer = io.BytesIO()
    prs.save(buffer)
    return buffer.getvalue()
