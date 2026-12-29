"""ReportLab PDF generator for TaskPilot study schedules."""

from __future__ import annotations

from io import BytesIO
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

DEEP_PURPLE = colors.HexColor("#6D28D9")
SOFT_LAVENDER = colors.HexColor("#F1ECFB")
DARK_INK = colors.HexColor("#171324")
MUTED_PLUM = colors.HexColor("#6A647D")
BORDER_SOFT = colors.HexColor("#E2DCEB")


def _fmt_minutes(minutes: int) -> str:
    h, m = divmod(int(minutes), 60)
    if h == 0:
        return f"{m} min"
    if m == 0:
        return f"{h} hr"
    return f"{h}h {m}m"


def build_study_plan_pdf(saved_plan: Dict[str, Any]) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=42,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()
    kicker_style = ParagraphStyle(
        "Kicker", parent=styles["Normal"], fontSize=9, textColor=DEEP_PURPLE, fontName="Helvetica-Bold", spaceAfter=4
    )
    title_style = ParagraphStyle(
        "TitleTP", parent=styles["Title"], fontSize=20, textColor=DARK_INK, alignment=0, spaceAfter=6
    )
    meta_style = ParagraphStyle(
        "MetaTP", parent=styles["Normal"], fontSize=9.5, textColor=MUTED_PLUM, spaceAfter=14
    )
    heading_style = ParagraphStyle(
        "HeadingTP", parent=styles["Heading2"], fontSize=12, textColor=DARK_INK, spaceBefore=14, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "BodyTP", parent=styles["Normal"], fontSize=9.5, textColor=DARK_INK, leading=14, spaceAfter=6
    )

    req = saved_plan["input"]
    plan = saved_plan["plan"]

    story = [
        Paragraph("TASKPILOT  |  PLAN SMART. STUDY BETTER. ACHIEVE MORE.", kicker_style),
        Paragraph(saved_plan["title"], title_style),
        Paragraph(
            f"{req['study_days']} Days  ·  {req['daily_study_hours']} hrs/day  ·  {req['preferred_timings']}",
            meta_style,
        ),
        Paragraph("Plan Overview", heading_style),
        Paragraph(plan["overview"], body_style),
        Paragraph(f"<b>Break Cadence:</b> {plan['recommended_break_pattern']}", body_style),
        Paragraph("Subject Time Allocation", heading_style),
    ]

    alloc_rows = [["Subject", "Time", "Share", "Focus", "Key Topics"]]
    for item in plan["subject_allocations"]:
        alloc_rows.append(
            [
                item["subject"],
                _fmt_minutes(item["total_minutes"]),
                f"{round(item['percentage'])}%",
                item["difficulty_tag"],
                ", ".join(item["key_topics"]),
            ]
        )

    alloc_table = Table(alloc_rows, colWidths=[105, 62, 46, 86, 215], repeatRows=1)
    alloc_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), DEEP_PURPLE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT_LAVENDER]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_SOFT),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(alloc_table)

    for day in plan["daily_schedule"]:
        story.append(
            Paragraph(
                f"{day['day_label']} — {day['date_hint']} ({_fmt_minutes(day['total_minutes'])} focused)",
                heading_style,
            )
        )
        story.append(Paragraph(day["focus_theme"], meta_style))

        rows = [["Time", "Type", "Subject", "Topic", "Len", "Strategy"]]
        for s in day["sessions"]:
            rows.append(
                [
                    s["time_slot"],
                    s["session_type"],
                    s["subject"],
                    s["topic"],
                    f"{s['duration_minutes']}m",
                    s["strategy"],
                ]
            )
        day_table = Table(rows, colWidths=[90, 52, 82, 108, 36, 146], repeatRows=1)
        day_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), SOFT_LAVENDER),
                    ("TEXTCOLOR", (0, 0), (-1, 0), DARK_INK),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER_SOFT),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(day_table)
        story.append(Spacer(1, 8))

    if plan.get("exam_readiness_tips"):
        story.append(Paragraph("Preparation Tips", heading_style))
        for tip in plan["exam_readiness_tips"]:
            story.append(Paragraph(f"• {tip}", body_style))

    doc.build(story)
    return buffer.getvalue()
