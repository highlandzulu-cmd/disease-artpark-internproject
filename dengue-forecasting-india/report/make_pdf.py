"""Renders report.md to report.pdf with compact styling (target: ~2 pages)."""
import re
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, ListFlowable, ListItem,
)

HERE = Path(__file__).parent
md = (HERE / "report.md").read_text()
lines = md.splitlines()

styles = getSampleStyleSheet()
title_style = ParagraphStyle("TitleC", parent=styles["Title"], fontSize=12.5, spaceAfter=1, leading=15)
subtitle_style = ParagraphStyle("SubtitleC", parent=styles["Normal"], fontSize=7.5, textColor=colors.grey, spaceAfter=5)
h2_style = ParagraphStyle("H2C", parent=styles["Heading2"], fontSize=10, spaceBefore=4, spaceAfter=1.5, textColor=colors.HexColor("#1a1a1a"))
body_style = ParagraphStyle("BodyC", parent=styles["Normal"], fontSize=7.8, leading=9.7, spaceAfter=2.2, alignment=4)
bullet_style = ParagraphStyle("BulletC", parent=body_style, leftIndent=14, spaceAfter=1.2)

def inline_md(text):
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<i>\1</i>", text)
    text = re.sub(r"`([^`]+?)`", r"<font face='Courier'>\1</font>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<link href="\2" color="blue">\1</link>', text)
    return text

story = []
i = 0
n = len(lines)
title_done = False

while i < n:
    line = lines[i].rstrip()

    if line.startswith("% ") and not title_done:
        content = line[2:]
        if len(story) == 0:
            story.append(Paragraph(inline_md(content), title_style))
        else:
            story.append(Paragraph(inline_md(content), subtitle_style))
        i += 1
        continue

    if line.startswith("## "):
        story.append(Paragraph(inline_md(line[3:]), h2_style))
        i += 1
        continue

    if line.startswith("|"):
        table_lines = []
        while i < n and lines[i].strip().startswith("|"):
            table_lines.append(lines[i].strip())
            i += 1
        rows = []
        for j, tl in enumerate(table_lines):
            if j == 1 and re.match(r"^\|[\s\-:|]+\|$", tl):
                continue
            cells = [c.strip() for c in tl.strip("|").split("|")]
            rows.append(cells)
        header = [Paragraph(f"<b>{inline_md(c)}</b>", body_style) for c in rows[0]]
        body_rows = [[Paragraph(inline_md(c), body_style) for c in r] for r in rows[1:]]
        data = [header] + body_rows
        ncols = len(rows[0])
        col_widths = [2.3 * inch] + [ (6.4 - 2.3) / (ncols - 1) * inch ] * (ncols - 1)
        t = Table(data, colWidths=col_widths, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeeeee")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(Spacer(1, 1))
        story.append(t)
        story.append(Spacer(1, 3))
        continue

    if line.startswith("- "):
        items = []
        while i < n and lines[i].strip().startswith("- "):
            txt = lines[i].strip()[2:]
            items.append(ListItem(Paragraph(inline_md(txt), bullet_style), leftIndent=12))
            i += 1
        story.append(ListFlowable(items, bulletType="bullet", start="•", leftIndent=10))
        story.append(Spacer(1, 3))
        continue

    if line.startswith("*(") and line.endswith(")*"):
        story.append(Paragraph(f"<i>{inline_md(line[1:-1])}</i>", ParagraphStyle("small", parent=body_style, fontSize=8, textColor=colors.grey)))
        i += 1
        continue

    if line.strip() == "":
        i += 1
        continue

    story.append(Paragraph(inline_md(line), body_style))
    i += 1

doc = SimpleDocTemplate(
    str(HERE / "report.pdf"), pagesize=letter,
    leftMargin=0.5 * inch, rightMargin=0.5 * inch,
    topMargin=0.3 * inch, bottomMargin=0.3 * inch,
    title="Forecasting Dengue Cases Across Indian States",
)
doc.build(story)
print(f"Wrote {HERE / 'report.pdf'}")
