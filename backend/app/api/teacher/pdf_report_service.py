"""
app/api/teacher/pdf_report_service.py
--------------------------------------

Phase 49 — Professional Academic PDF Reporting Service Layer.

Generates deterministic, styled, production-grade PDF documents for:
1. Individual Student 360° Academic Intelligence Reports
2. Institution-Scoped Cohort Intelligence Reports

Reuses existing Phase 40 structured data models without duplicating
academic analytical calculations or executing redundant database queries.
Enforces strict in-memory generation via io.BytesIO and non-causal safeguards.
"""

from __future__ import annotations

import io
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape as _xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.database.schemas.academic_report import (
    CohortAcademicReportResponse,
    StudentAcademicReportResponse,
)

# ---------------------------------------------------------------------------
# Visual Design Tokens & Color Palette (EDU-VISION Brand System)
# ---------------------------------------------------------------------------

COLOR_NAVY = colors.HexColor("#0F172A")        # slate-900
COLOR_PRIMARY = colors.HexColor("#1E293B")     # slate-800
COLOR_INDIGO = colors.HexColor("#4338CA")      # indigo-700
COLOR_INDIGO_LIGHT = colors.HexColor("#EEF2FF")# indigo-50
COLOR_SLATE_MUTED = colors.HexColor("#64748B") # slate-500
COLOR_BORDER = colors.HexColor("#E2E8F0")      # slate-200
COLOR_BG_LIGHT = colors.HexColor("#F8FAFC")    # slate-50
COLOR_BG_SUBTLE = colors.HexColor("#F1F5F9")   # slate-100

COLOR_SUCCESS = colors.HexColor("#059669")     # emerald-600
COLOR_SUCCESS_BG = colors.HexColor("#ECFDF5")  # emerald-50
COLOR_WARNING = colors.HexColor("#D97706")     # amber-600
COLOR_WARNING_BG = colors.HexColor("#FFFBEB")  # amber-50
COLOR_WARNING_BORDER = colors.HexColor("#FCD34D")# amber-300
COLOR_DANGER = colors.HexColor("#DC2626")      # red-600
COLOR_DANGER_BG = colors.HexColor("#FEF2F2")   # red-50
COLOR_INFO = colors.HexColor("#0284C7")        # sky-600
COLOR_INFO_BG = colors.HexColor("#F0F9FF")     # sky-50


# ---------------------------------------------------------------------------
# Numbered Canvas (Two-Pass for Total Page Count and Header/Footer)
# ---------------------------------------------------------------------------

class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas that computes the total number of pages dynamically
    and draws consistent running headers and footers without margin clipping.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._saved_page_states: List[Dict[str, Any]] = []

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, num_pages: int) -> None:
        self.saveState()

        # Usable margins: left=36, right=576, bottom=26, top=762 (letter is 612x792)
        # Running Header on page 2 and later
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 7.5)
            self.setFillColor(COLOR_INDIGO)
            self.drawString(36, 762, "EDU-VISION")
            self.setFont("Helvetica", 7.5)
            self.setFillColor(COLOR_SLATE_MUTED)
            self.drawString(88, 762, "|   Academic Performance & Intelligence Dossier")
            self.drawRightString(576, 762, "CONFIDENTIAL INSTITUTIONAL RECORD")
            self.setStrokeColor(COLOR_BORDER)
            self.setLineWidth(0.5)
            self.line(36, 756, 576, 756)

        # Running Footer on all pages
        self.setStrokeColor(COLOR_BORDER)
        self.setLineWidth(0.5)
        self.line(36, 34, 576, 34)

        self.setFont("Helvetica", 7.5)
        self.setFillColor(COLOR_SLATE_MUTED)
        self.drawString(36, 22, "EDU-VISION AI Platform   |   Academic Intelligence & Evaluation System")
        page_str = f"Page {self._pageNumber} of {num_pages}"
        self.drawRightString(576, 22, page_str)

        self.restoreState()


# ---------------------------------------------------------------------------
# Style Factory & Helpers
# ---------------------------------------------------------------------------

def _build_styles() -> Dict[str, ParagraphStyle]:
    """Build a unified typography system for EDU-VISION reports."""
    base = getSampleStyleSheet()

    styles = {
        "DocTitle": ParagraphStyle(
            "DocTitle",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=19,
            textColor=COLOR_NAVY,
            spaceAfter=2,
        ),
        "DocSubtitle": ParagraphStyle(
            "DocSubtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=COLOR_SLATE_MUTED,
            spaceAfter=6,
        ),
        "SectionHeader": ParagraphStyle(
            "SectionHeader",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            textColor=COLOR_NAVY,
            spaceBefore=10,
            spaceAfter=4,
        ),
        "SubSectionHeader": ParagraphStyle(
            "SubSectionHeader",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=COLOR_PRIMARY,
            spaceBefore=6,
            spaceAfter=2,
        ),
        "Body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10.5,
            textColor=COLOR_PRIMARY,
        ),
        "BodyBold": ParagraphStyle(
            "BodyBold",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10.5,
            textColor=COLOR_PRIMARY,
        ),
        "BodyMuted": ParagraphStyle(
            "BodyMuted",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9.5,
            textColor=COLOR_SLATE_MUTED,
        ),
        "TableHeader": ParagraphStyle(
            "TableHeader",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9.5,
            textColor=COLOR_NAVY,
        ),
        "TableCell": ParagraphStyle(
            "TableCell",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9.5,
            textColor=COLOR_PRIMARY,
        ),
        "TableCellBold": ParagraphStyle(
            "TableCellBold",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9.5,
            textColor=COLOR_PRIMARY,
        ),
        "BadgeText": ParagraphStyle(
            "BadgeText",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7,
            leading=8,
            alignment=1,  # Center
        ),
        "DisclaimerHeader": ParagraphStyle(
            "DisclaimerHeader",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#92400E"),  # amber-800
        ),
        "DisclaimerBody": ParagraphStyle(
            "DisclaimerBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor("#78350F"),  # amber-900
        ),
        "CardValue": ParagraphStyle(
            "CardValue",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=15,
            alignment=1,
            textColor=COLOR_INDIGO,
        ),
        "CardLabel": ParagraphStyle(
            "CardLabel",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7,
            leading=8.5,
            alignment=1,
            textColor=COLOR_SLATE_MUTED,
        ),
    }
    return styles


def _find_logo_path() -> Optional[str]:
    """Safely locate the application logo image on disk if available."""
    candidates = [
        # Relative to project workspace
        os.path.join("frontend", "public", "edu_vision_icon.png"),
        os.path.join("..", "frontend", "public", "edu_vision_icon.png"),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "frontend", "public", "edu_vision_icon.png")),
    ]
    for c in candidates:
        if os.path.exists(c):
            return os.path.abspath(c)
    return None


def _esc(value: Any) -> str:
    """Escape dynamic text for safe inclusion in ReportLab XML Paragraph markup."""
    if value is None:
        return ""
    return _xml_escape(str(value), {'"': "&quot;", "'": "&apos;"})


def _format_score(score: Optional[float]) -> str:
    """Format numeric score safely with percentage."""
    if score is None:
        return "N/A"
    return f"{score:.1f}%"


def _format_date(iso_str: Optional[str]) -> str:
    """Format ISO date string for clean document display."""
    if not iso_str:
        return "N/A"
    try:
        clean = iso_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean)
        return dt.strftime("%b %d, %Y %H:%M UTC")
    except Exception:
        return str(iso_str)[:19]


def _make_badge(text: str, bg_color: colors.Color, text_color: colors.Color) -> Table:
    """Build a styled inline badge using a bordered single-cell table."""
    p_style = ParagraphStyle(
        "Bdg",
        fontName="Helvetica-Bold",
        fontSize=6.5,
        leading=7.5,
        alignment=1,
        textColor=text_color,
    )
    p = Paragraph(f"<b>{_esc(text.upper())}</b>", p_style)
    t = Table([[p]], colWidths=[None])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg_color),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def _make_metric_card(
    label: str,
    value: str,
    subtext: str,
    styles: Dict[str, ParagraphStyle],
    width: float = 125,
    highlight_color: colors.Color = COLOR_INDIGO,
) -> Table:
    """Build a standardized KPI metric card."""
    val_style = ParagraphStyle(
        f"CardVal_{label}",
        parent=styles["CardValue"],
        textColor=highlight_color,
    )
    p_val = Paragraph(f"<b>{_esc(value)}</b>", val_style)
    p_lbl = Paragraph(f"<b>{_esc(label.upper())}</b>", styles["CardLabel"])
    p_sub = Paragraph(_esc(subtext), styles["CardLabel"])

    t = Table([[p_val], [p_lbl], [p_sub]], colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_BG_LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (0, 0), 6),
        ("BOTTOMPADDING", (0, 0), (0, 0), 1),
        ("TOPPADDING", (0, 1), (0, 1), 1),
        ("BOTTOMPADDING", (0, 1), (0, 1), 1),
        ("TOPPADDING", (0, 2), (0, 2), 0),
        ("BOTTOMPADDING", (0, 2), (0, 2), 5),
    ]))
    return t


def _build_observational_disclaimer(styles: Dict[str, ParagraphStyle]) -> Table:
    """
    Standard mandatory non-causal disclaimer callout box.
    Enforces Phase 48 causal safeguards across all generated PDFs.
    """
    header_p = Paragraph(
        "<b>MANDATORY NON-CAUSAL SAFEGUARD &amp; OBSERVATIONAL METHODOLOGY</b>",
        styles["DisclaimerHeader"],
    )
    body_p = Paragraph(
        "Observed score and performance changes following faculty interventions represent observational comparisons "
        "and do <b>not</b> establish causation. External factors such as curriculum progression, student self-study, "
        "and unmeasured academic variables are not controlled in observational pre/post metrics. This report is provided "
        "strictly for pedagogical decision support and diagnostic intelligence.",
        styles["DisclaimerBody"],
    )
    table = Table([[header_p], [Spacer(1, 2)], [body_p]], colWidths=[540])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_WARNING_BG),
        ("BOX", (0, 0), (-1, -1), 0.75, COLOR_WARNING_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return table


# ---------------------------------------------------------------------------
# Student 360° Academic PDF Report Generator
# ---------------------------------------------------------------------------

def build_student_academic_pdf(report: StudentAcademicReportResponse) -> bytes:
    """
    Render a comprehensive 360° Student Academic Report into PDF bytes.
    Consumes existing StudentAcademicReportResponse data model without re-querying.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=42,
        bottomMargin=42,
    )
    styles = _build_styles()
    story: List[Any] = []

    # 1. Header Block with Branding & Institution
    logo_path = _find_logo_path()
    logo_flowable = None
    if logo_path:
        try:
            logo_flowable = Image(logo_path, width=28, height=28)
        except Exception:
            logo_flowable = None

    inst_name = report.student_identity.institution_name or "Academic Institution"
    title_text = "STUDENT 360° ACADEMIC PERFORMANCE DOSSIER"
    gen_time_str = _format_date(report.report_metadata.generated_at)
    reporting_period = report.report_metadata.reporting_period

    if logo_flowable:
        brand_cell = Table([
            [logo_flowable, Paragraph(f"<b>EDU-VISION</b><br/><font size=7 color='#64748B'>{_esc(inst_name)}</font>", styles["Body"])]
        ], colWidths=[34, 250])
        brand_cell.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
    else:
        brand_cell = Paragraph(
            f"<b><font size=12 color='#4338CA'>EDU-VISION</font></b><br/>"
            f"<font size=8 color='#64748B'>{_esc(inst_name)}</font>",
            styles["Body"],
        )

    # Sufficiency badge
    suff = (report.report_metadata.data_sufficiency or "insufficient").lower()
    if suff == "sufficient":
        badge = _make_badge("Sufficient Evidence", COLOR_SUCCESS_BG, COLOR_SUCCESS)
    elif suff == "moderate":
        badge = _make_badge("Moderate Evidence", COLOR_INFO_BG, COLOR_INFO)
    else:
        badge = _make_badge("Insufficient Data", COLOR_WARNING_BG, COLOR_WARNING)

    meta_table = Table([
        [
            brand_cell,
            Table([
                [Paragraph(f"<b>Generated:</b> {_esc(gen_time_str)}", styles["TableCell"])],
                [Paragraph(f"<b>Reporting Scope:</b> {_esc(reporting_period)}", styles["TableCell"])],
                [badge],
            ], colWidths=[240]),
        ]
    ], colWidths=[300, 240])
    meta_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=1.5, color=COLOR_INDIGO, spaceBefore=2, spaceAfter=8))
    story.append(Paragraph(f"<b>{title_text}</b>", styles["DocTitle"]))
    story.append(Paragraph("Verified institutional academic intelligence combining evaluative metrics, competency diagnostics, and intervention tracking.", styles["DocSubtitle"]))
    story.append(Spacer(1, 4))

    # 2. Student Identity Card
    st_id = report.student_identity
    identity_data = [
        [
            Paragraph("<b>Student Full Name:</b>", styles["TableCellBold"]),
            Paragraph(_esc(st_id.full_name or "Student"), styles["TableCell"]),
            Paragraph("<b>University Seat No (USN):</b>", styles["TableCellBold"]),
            Paragraph(_esc(st_id.usn or "N/A"), styles["TableCellBold"]),
        ],
        [
            Paragraph("<b>Branch / Department:</b>", styles["TableCellBold"]),
            Paragraph(_esc(st_id.branch or "General"), styles["TableCell"]),
            Paragraph("<b>Semester &amp; Section:</b>", styles["TableCellBold"]),
            Paragraph(
                _esc(f"Sem {st_id.semester or 'N/A'}" + (f" - Sec {st_id.section}" if st_id.section else "")),
                styles["TableCell"],
            ),
        ],
        [
            Paragraph("<b>Academic Year:</b>", styles["TableCellBold"]),
            Paragraph(_esc(st_id.academic_year or "Current Academic Year"), styles["TableCell"]),
            Paragraph("<b>Student Reference ID:</b>", styles["TableCellBold"]),
            Paragraph(f"<font size=6.5>{_esc(st_id.id[:18])}...</font>" if len(st_id.id) > 18 else _esc(st_id.id), styles["TableCell"]),
        ],
    ]
    ident_table = Table(identity_data, colWidths=[120, 150, 130, 140])
    ident_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_BG_LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(ident_table)
    story.append(Spacer(1, 8))

    # 3. Performance Summary & Diagnostic Classification
    story.append(Paragraph("1. ACADEMIC PERFORMANCE &amp; DIAGNOSTIC CLASSIFICATION", styles["SectionHeader"]))

    perf = report.performance_summary
    overall_sc = _format_score(perf.overall_score)
    recent_sc = _format_score(perf.recent_score)
    trend_lbl = perf.trend.replace("_", " ").upper() if perf.trend else "INSUFFICIENT DATA"
    evals_cnt = f"{perf.evaluations_count} Attempts"

    # KPI Metric Cards
    trend_color = COLOR_SUCCESS if "IMPROV" in trend_lbl else (COLOR_DANGER if "DECLIN" in trend_lbl else COLOR_INDIGO)
    card_overall = _make_metric_card("Overall Mastery", overall_sc, "Cumulative Average", styles, width=130)
    card_recent = _make_metric_card("Recent Velocity", recent_sc, "Last 3 Attempts", styles, width=130)
    card_trend = _make_metric_card("Performance Trend", trend_lbl, "Trajectory Profile", styles, width=140, highlight_color=trend_color)
    card_evals = _make_metric_card("Evaluations", evals_cnt, "Total Assessed", styles, width=130)

    cards_table = Table([[card_overall, card_recent, card_trend, card_evals]], colWidths=[133, 133, 140, 134])
    cards_table.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(cards_table)
    story.append(Spacer(1, 6))

    # Diagnostic Classification Banner
    diag = report.learner_classification
    diag_conf = f"{int(diag.confidence * 100)}%" if diag.confidence else "N/A"
    diag_table_data = [
        [
            Paragraph(f"<b>DIAGNOSTIC STATUS:</b> {_esc(diag.classification_label.upper())} ({_esc(diag.classification)})", styles["TableCellBold"]),
            Paragraph(f"<b>Confidence:</b> {_esc(diag_conf)}", styles["TableCellBold"]),
        ],
        [
            Paragraph(f"<b>Diagnostic Rationale:</b> {_esc(diag.rationale)}", styles["TableCell"]),
            Paragraph("", styles["TableCell"]),
        ],
    ]
    diag_box = Table(diag_table_data, colWidths=[400, 140])
    diag_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_INDIGO_LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.75, COLOR_INDIGO),
        ("SPAN", (0, 1), (1, 1)),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(diag_box)
    story.append(Spacer(1, 6))

    # Topic Mastery Breakdown Table
    if perf.topic_mastery:
        topic_rows = [
            [
                Paragraph("<b>Curriculum Topic / Domain</b>", styles["TableHeader"]),
                Paragraph("<b>Attempts</b>", styles["TableHeader"]),
                Paragraph("<b>Average Mastery</b>", styles["TableHeader"]),
                Paragraph("<b>Competency Status</b>", styles["TableHeader"]),
            ]
        ]
        for t_name, m_data in sorted(perf.topic_mastery.items()):
            attempts_c = str(m_data.get("attempts", 0))
            avg_sc = m_data.get("average_score")
            avg_sc_str = _format_score(avg_sc)
            if avg_sc is not None:
                if avg_sc >= 75.0:
                    status_badge = _make_badge("Strong", COLOR_SUCCESS_BG, COLOR_SUCCESS)
                elif avg_sc >= 50.0:
                    status_badge = _make_badge("Moderate", COLOR_INFO_BG, COLOR_INFO)
                else:
                    status_badge = _make_badge("Needs Focus", COLOR_DANGER_BG, COLOR_DANGER)
            else:
                status_badge = _make_badge("No Data", COLOR_BG_SUBTLE, COLOR_SLATE_MUTED)

            topic_rows.append([
                Paragraph(_esc(t_name), styles["TableCellBold"]),
                Paragraph(_esc(attempts_c), styles["TableCell"]),
                Paragraph(_esc(avg_sc_str), styles["TableCellBold"]),
                status_badge,
            ])

        topic_table = Table(topic_rows, colWidths=[240, 70, 110, 120])
        topic_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_BG_SUBTLE),
            ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(topic_table)
    else:
        empty_topic_p = Paragraph(
            "<i>Insufficient evaluation data to generate a detailed topic mastery breakdown.</i>",
            styles["BodyMuted"],
        )
        story.append(empty_topic_p)

    story.append(Spacer(1, 8))

    # 2. Learning Profile & Diagnosed Gaps
    story.append(Paragraph("2. LEARNING PROFILE &amp; DIAGNOSED GAPS", styles["SectionHeader"]))
    if report.learning_gaps:
        gaps_rows = [
            [
                Paragraph("<b>Target Topic</b>", styles["TableHeader"]),
                Paragraph("<b>Gap Type</b>", styles["TableHeader"]),
                Paragraph("<b>Severity</b>", styles["TableHeader"]),
                Paragraph("<b>Pedagogical Diagnosis &amp; Remediation</b>", styles["TableHeader"]),
            ]
        ]
        for g in report.learning_gaps[:6]:  # Show up to top 6 gaps
            sev = (g.get("severity") or "LOW").upper()
            sev_badge = (
                _make_badge("High", COLOR_DANGER_BG, COLOR_DANGER)
                if "HIGH" in sev
                else (_make_badge("Medium", COLOR_WARNING_BG, COLOR_WARNING) if "MED" in sev else _make_badge("Low", COLOR_INFO_BG, COLOR_INFO))
            )
            g_desc = g.get("description") or g.get("reason") or "Conceptual weakness identified from evaluation errors."
            remed = g.get("recommended_action") or g.get("remediation")
            full_txt = _esc(g_desc) + (f"<br/><b>Action:</b> {_esc(remed)}" if remed else "")

            gaps_rows.append([
                Paragraph(_esc(g.get("topic") or "General"), styles["TableCellBold"]),
                Paragraph(_esc((g.get("gap_type") or "CONCEPTUAL").replace("_", " ")), styles["TableCell"]),
                sev_badge,
                Paragraph(full_txt, styles["TableCell"]),
            ])

        gaps_table = Table(gaps_rows, colWidths=[110, 85, 75, 270])
        gaps_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_BG_SUBTLE),
            ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(gaps_table)
    else:
        story.append(Paragraph(
            "<b>No Critical Learning Gaps Diagnosed:</b> Student demonstrates adequate conceptual alignment across evaluated competencies.",
            styles["Body"],
        ))

    story.append(Spacer(1, 8))

    # 3. Personalized Pedagogical Recommendations
    story.append(Paragraph("3. PERSONALIZED PEDAGOGICAL RECOMMENDATIONS", styles["SectionHeader"]))
    if report.personalized_recommendations:
        recs_rows = [
            [
                Paragraph("<b>Priority</b>", styles["TableHeader"]),
                Paragraph("<b>Focus Domain</b>", styles["TableHeader"]),
                Paragraph("<b>Prescribed Pedagogical Directive</b>", styles["TableHeader"]),
            ]
        ]
        for r in report.personalized_recommendations[:5]:
            prio = (r.get("priority") or "MEDIUM").upper()
            prio_badge = (
                _make_badge("High", COLOR_DANGER_BG, COLOR_DANGER)
                if "HIGH" in prio
                else (_make_badge("Medium", COLOR_WARNING_BG, COLOR_WARNING) if "MED" in prio else _make_badge("Low", COLOR_INFO_BG, COLOR_INFO))
            )
            act_txt = r.get("action") or r.get("title") or r.get("recommendation") or "Review core concepts."
            details = r.get("description") or r.get("suggested_resource") or ""
            comb_txt = f"<b>{_esc(act_txt)}</b>" + (f"<br/><font size=7 color='#64748B'>{_esc(details)}</font>" if details else "")

            recs_rows.append([
                prio_badge,
                Paragraph(_esc(r.get("topic") or "General"), styles["TableCellBold"]),
                Paragraph(comb_txt, styles["TableCell"]),
            ])

        recs_table = Table(recs_rows, colWidths=[70, 110, 360])
        recs_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_BG_SUBTLE),
            ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(recs_table)
    else:
        story.append(Paragraph("<i>No individualized recommendations generated at this time.</i>", styles["BodyMuted"]))

    story.append(Spacer(1, 8))

    # 4. Faculty Interventions & Tracking History
    story.append(Paragraph("4. FACULTY INTERVENTIONS &amp; HISTORICAL DOSSIER", styles["SectionHeader"]))
    if report.intervention_history:
        int_rows = [
            [
                Paragraph("<b>Intervention Type</b>", styles["TableHeader"]),
                Paragraph("<b>Status</b>", styles["TableHeader"]),
                Paragraph("<b>Date Logged</b>", styles["TableHeader"]),
                Paragraph("<b>Target Topic</b>", styles["TableHeader"]),
                Paragraph("<b>Objective &amp; Action Taken</b>", styles["TableHeader"]),
            ]
        ]
        for it in report.intervention_history[:5]:
            st_val = it.status.value if hasattr(it.status, "value") else str(it.status)
            if st_val == "COMPLETED":
                st_badge = _make_badge("Completed", COLOR_SUCCESS_BG, COLOR_SUCCESS)
            elif st_val in ["IN_PROGRESS", "ACKNOWLEDGED"]:
                st_badge = _make_badge(st_val.replace("_", " "), COLOR_INFO_BG, COLOR_INFO)
            elif st_val == "DISMISSED":
                st_badge = _make_badge("Dismissed", COLOR_BG_SUBTLE, COLOR_SLATE_MUTED)
            else:
                st_badge = _make_badge("Recommended", COLOR_WARNING_BG, COLOR_WARNING)

            date_str = str(it.created_at)[:10] if it.created_at else "N/A"
            reason_txt = it.reason or "Targeted academic remediation directive."

            int_rows.append([
                Paragraph(_esc(it.intervention_type.replace("_", " ")), styles["TableCellBold"]),
                st_badge,
                Paragraph(_esc(date_str), styles["TableCell"]),
                Paragraph(_esc(it.topic or "General"), styles["TableCell"]),
                Paragraph(_esc(reason_txt), styles["TableCell"]),
            ])

        int_table = Table(int_rows, colWidths=[105, 80, 65, 90, 200])
        int_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_BG_SUBTLE),
            ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(int_table)
    else:
        story.append(Paragraph("<i>No faculty interventions recorded for this student to date.</i>", styles["BodyMuted"]))

    story.append(Spacer(1, 8))

    # 5. Intervention Outcomes & Evidence Quality (Phase 48)
    story.append(Paragraph("5. INTERVENTION OUTCOMES &amp; EVIDENCE QUALITY", styles["SectionHeader"]))
    outcomes = report.intervention_outcomes
    if outcomes and outcomes.completed_intervention_count > 0:
        ev_quality = (outcomes.overall_evidence_quality or "INSUFFICIENT").upper()
        if "HIGH" in ev_quality:
            ev_badge = _make_badge("High Quality Evidence", COLOR_SUCCESS_BG, COLOR_SUCCESS)
        elif "MOD" in ev_quality:
            ev_badge = _make_badge("Moderate Evidence", COLOR_INFO_BG, COLOR_INFO)
        else:
            ev_badge = _make_badge("Limited Evidence", COLOR_WARNING_BG, COLOR_WARNING)

        delta_val = outcomes.average_delta
        delta_str = f"{delta_val:+.1f} pp" if delta_val is not None else "N/A"
        delta_color = COLOR_SUCCESS if (delta_val or 0) > 0 else (COLOR_DANGER if (delta_val or 0) < 0 else COLOR_PRIMARY)

        out_summary_data = [
            [
                Paragraph("<b>Completed Interventions:</b>", styles["TableCellBold"]),
                Paragraph(str(outcomes.completed_intervention_count), styles["TableCellBold"]),
                Paragraph("<b>Observed Pre/Post Delta:</b>", styles["TableCellBold"]),
                Paragraph(f"<font color='{delta_color.hexval()}'><b>{delta_str}</b></font>", styles["TableCellBold"]),
            ],
            [
                Paragraph("<b>Outcome Trajectory:</b>", styles["TableCellBold"]),
                Paragraph(
                    f"Improved: {outcomes.improved_count} | Stable: {outcomes.stable_count} | Declined: {outcomes.declined_count}",
                    styles["TableCell"],
                ),
                Paragraph("<b>Evidence Quality Tier:</b>", styles["TableCellBold"]),
                ev_badge,
            ],
        ]
        out_table = Table(out_summary_data, colWidths=[130, 140, 130, 140])
        out_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), COLOR_BG_LIGHT),
            ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(out_table)
    else:
        story.append(Paragraph(
            "<i>No completed faculty interventions available for pre/post evaluation outcome comparison.</i>",
            styles["BodyMuted"],
        ))

    story.append(Spacer(1, 10))

    # 6. Mandatory Non-Causal Safeguard Box (Phase 48 compliance)
    story.append(KeepTogether([_build_observational_disclaimer(styles)]))

    # Build the document
    doc.build(story, canvasmaker=NumberedCanvas)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


# ---------------------------------------------------------------------------
# Cohort Academic Intelligence PDF Report Generator
# ---------------------------------------------------------------------------

def build_cohort_academic_pdf(report: CohortAcademicReportResponse) -> bytes:
    """
    Render an Institution-Scoped Cohort Intelligence Report into PDF bytes.
    Consumes existing CohortAcademicReportResponse data model without re-querying.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=42,
        bottomMargin=42,
    )
    styles = _build_styles()
    story: List[Any] = []

    # 1. Header Block with Branding & Filters
    logo_path = _find_logo_path()
    logo_flowable = None
    if logo_path:
        try:
            logo_flowable = Image(logo_path, width=28, height=28)
        except Exception:
            logo_flowable = None

    inst_name = report.institution_name or "Academic Institution"
    title_text = "COHORT ACADEMIC INTELLIGENCE & EVALUATION REPORT"
    gen_time_str = _format_date(report.report_metadata.generated_at)

    if logo_flowable:
        brand_cell = Table([
            [logo_flowable, Paragraph(f"<b>EDU-VISION</b><br/><font size=7 color='#64748B'>{inst_name}</font>", styles["Body"])]
        ], colWidths=[34, 250])
        brand_cell.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
    else:
        brand_cell = Paragraph(
            f"<b><font size=12 color='#4338CA'>EDU-VISION</font></b><br/>"
            f"<font size=8 color='#64748B'>{inst_name}</font>",
            styles["Body"],
        )

    # Active Cohort Filters
    filters = report.filters_applied or {}
    filter_strs = []
    if filters.get("branch"):
        filter_strs.append(f"Branch: {filters['branch']}")
    if filters.get("semester"):
        filter_strs.append(f"Sem: {filters['semester']}")
    if filters.get("section"):
        filter_strs.append(f"Sec: {filters['section']}")
    if filters.get("classification"):
        filter_strs.append(f"Class: {filters['classification']}")
    filter_label = " | ".join(filter_strs) if filter_strs else "All Enrolled Students"

    meta_table = Table([
        [
            brand_cell,
            Table([
                [Paragraph(f"<b>Generated:</b> {_esc(gen_time_str)}", styles["TableCell"])],
                [Paragraph(f"<b>Cohort Scope:</b> {_esc(filter_label)}", styles["TableCellBold"])],
                [Paragraph(f"<b>Period:</b> {_esc(report.report_metadata.reporting_period)}", styles["TableCell"])],
            ], colWidths=[240]),
        ]
    ], colWidths=[300, 240])
    meta_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=1.5, color=COLOR_INDIGO, spaceBefore=2, spaceAfter=8))
    story.append(Paragraph(f"<b>{title_text}</b>", styles["DocTitle"]))
    story.append(Paragraph("Aggregated institution-scoped academic intelligence across learner distributions, competencies, gaps, and faculty interventions.", styles["DocSubtitle"]))
    story.append(Spacer(1, 4))

    # 2. Cohort Enrollment & Evidence Sufficiency Summary
    story.append(Paragraph("1. COHORT ENROLLMENT &amp; EVIDENCE SUFFICIENCY", styles["SectionHeader"]))

    summary = report.cohort_summary or {}
    tot_students = summary.get("total_students", 0)
    suff_students = summary.get("students_with_sufficient_data", 0)
    insuff_students = summary.get("students_with_insufficient_data", 0)
    cov_pct = round((suff_students / tot_students * 100), 1) if tot_students > 0 else 0.0

    card_tot = _make_metric_card("Total Enrolled", str(tot_students), "Cohort Size", styles, width=130)
    card_suff = _make_metric_card("Sufficient Data", str(suff_students), f"{cov_pct}% Coverage", styles, width=130, highlight_color=COLOR_SUCCESS)
    card_insuff = _make_metric_card("Sparse / No Data", str(insuff_students), "Requires Attempts", styles, width=140, highlight_color=COLOR_WARNING)
    card_evals = _make_metric_card("Evaluations", str(report.report_metadata.evaluation_count), "Total Graded", styles, width=130)

    cards_table = Table([[card_tot, card_suff, card_insuff, card_evals]], colWidths=[133, 133, 140, 134])
    cards_table.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(cards_table)
    story.append(Spacer(1, 8))

    # 3. Learner Classification & Trajectory Distribution
    story.append(Paragraph("2. LEARNER CLASSIFICATION &amp; TRAJECTORY DISTRIBUTION", styles["SectionHeader"]))

    dist = report.learner_distribution or {}
    dist_rows = [
        [
            Paragraph("<b>Classification Category</b>", styles["TableHeader"]),
            Paragraph("<b>Student Count</b>", styles["TableHeader"]),
            Paragraph("<b>Cohort %</b>", styles["TableHeader"]),
            Paragraph("<b>Profile Indication</b>", styles["TableHeader"]),
        ]
    ]

    labels_map = [
        ("high_performing", "High Performing", COLOR_SUCCESS_BG, COLOR_SUCCESS, "Demonstrating accelerated concept mastery."),
        ("good", "Good Competency", COLOR_INFO_BG, COLOR_INFO, "Consistent proficiency across curriculum topics."),
        ("developing", "Developing", COLOR_WARNING_BG, COLOR_WARNING, "Foundational skills active; benefits from practice."),
        ("needs_improvement", "Needs Improvement", COLOR_DANGER_BG, COLOR_DANGER, "Significant gaps identified requiring attention."),
        ("insufficient_data", "Insufficient Data", COLOR_BG_SUBTLE, COLOR_SLATE_MUTED, "Fewer than 3 attempts; baseline forming."),
    ]

    for k, display_lbl, bg_col, txt_col, desc in labels_map:
        cnt = dist.get(k, 0)
        pct = f"{(cnt / tot_students * 100):.1f}%" if tot_students > 0 else "0.0%"
        badge = _make_badge(display_lbl, bg_col, txt_col)
        dist_rows.append([
            badge,
            Paragraph(str(cnt), styles["TableCellBold"]),
            Paragraph(pct, styles["TableCell"]),
            Paragraph(desc, styles["TableCell"]),
        ])

    dist_table = Table(dist_rows, colWidths=[130, 80, 70, 260])
    dist_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_BG_SUBTLE),
        ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(dist_table)
    story.append(Spacer(1, 8))

    # Trajectory Summary
    traj = report.performance_trajectory_distribution or {}
    traj_text = (
        f"<b>Trajectory Breakdown:</b> "
        f"Improving: <b>{traj.get('improving', 0)}</b>  |  "
        f"Stable: <b>{traj.get('stable', 0)}</b>  |  "
        f"Declining: <b>{traj.get('declining', 0)}</b>  |  "
        f"Insufficient Observations: <b>{traj.get('insufficient_data', 0)}</b>"
    )
    story.append(Paragraph(traj_text, styles["Body"]))
    story.append(Spacer(1, 8))

    # 4. Common Learning Gaps Across Cohort
    story.append(Paragraph("3. PREVALENT LEARNING GAPS &amp; FREQUENCY", styles["SectionHeader"]))
    if report.common_learning_gaps:
        gap_rows = [
            [
                Paragraph("<b>Topic / Conceptual Area</b>", styles["TableHeader"]),
                Paragraph("<b>Gap Type</b>", styles["TableHeader"]),
                Paragraph("<b>Affected Students</b>", styles["TableHeader"]),
                Paragraph("<b>Prevalence Rate</b>", styles["TableHeader"]),
            ]
        ]
        for g in report.common_learning_gaps[:6]:
            aff_cnt = g.get("affected_students_count", 0)
            prev_pct = f"{(aff_cnt / tot_students * 100):.1f}%" if tot_students > 0 else "0.0%"
            gap_rows.append([
                Paragraph(_esc(g.get("topic") or "General"), styles["TableCellBold"]),
                Paragraph(_esc((g.get("gap_type") or "CONCEPTUAL").replace("_", " ")), styles["TableCell"]),
                Paragraph(f"{_esc(aff_cnt)} students", styles["TableCellBold"]),
                Paragraph(_esc(prev_pct), styles["TableCell"]),
            ])

        gap_table = Table(gap_rows, colWidths=[180, 140, 110, 110])
        gap_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_BG_SUBTLE),
            ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(gap_table)
    else:
        story.append(Paragraph("<i>No systemic learning gaps detected across the cohort.</i>", styles["BodyMuted"]))

    story.append(Spacer(1, 8))

    # 5. Cohort Intervention Statistics & Outcomes
    story.append(Paragraph("4. FACULTY INTERVENTIONS &amp; AGGREGATE OUTCOMES", styles["SectionHeader"]))
    int_stats = report.intervention_statistics or {}
    out_summary = report.intervention_outcome_summary or {}

    recorded_cnt = int_stats.get("total_recorded_interventions", 0)
    active_cnt = int_stats.get("active_in_flight", 0)
    completed_cnt = int_stats.get("completed", 0)
    dismissed_cnt = int_stats.get("dismissed", 0)

    avg_delta = out_summary.get("average_score_delta")
    delta_str = f"{avg_delta:+.1f} pp" if avg_delta is not None else "N/A"

    int_summary_data = [
        [
            Paragraph("<b>Total Recorded:</b>", styles["TableCellBold"]),
            Paragraph(str(recorded_cnt), styles["TableCellBold"]),
            Paragraph("<b>Active In-Flight:</b>", styles["TableCellBold"]),
            Paragraph(str(active_cnt), styles["TableCellBold"]),
        ],
        [
            Paragraph("<b>Completed Directives:</b>", styles["TableCellBold"]),
            Paragraph(str(completed_cnt), styles["TableCellBold"]),
            Paragraph("<b>Average Pre/Post Delta:</b>", styles["TableCellBold"]),
            Paragraph(f"<b>{delta_str}</b>", styles["TableCellBold"]),
        ],
        [
            Paragraph("<b>Evaluated Outcomes:</b>", styles["TableCellBold"]),
            Paragraph(
                f"Improved: {out_summary.get('improved_count', 0)}  |  Stable: {out_summary.get('stable_count', 0)}  |  Declined: {out_summary.get('declined_count', 0)}",
                styles["TableCell"],
            ),
            Paragraph("<b>Dismissed / Closed:</b>", styles["TableCellBold"]),
            Paragraph(str(dismissed_cnt), styles["TableCell"]),
        ],
    ]
    int_summary_table = Table(int_summary_data, colWidths=[130, 140, 130, 140])
    int_summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_BG_LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(int_summary_table)
    story.append(Spacer(1, 8))

    # 6. Students Requiring Academic Attention
    if report.students_needing_attention:
        story.append(Paragraph("5. STUDENTS REQUIRING ACADEMIC ATTENTION", styles["SectionHeader"]))
        attn_rows = [
            [
                Paragraph("<b>USN</b>", styles["TableHeader"]),
                Paragraph("<b>Student Name</b>", styles["TableHeader"]),
                Paragraph("<b>Branch / Sem</b>", styles["TableHeader"]),
                Paragraph("<b>Score</b>", styles["TableHeader"]),
                Paragraph("<b>Attention Rationale</b>", styles["TableHeader"]),
            ]
        ]
        for s in report.students_needing_attention[:8]:
            sc_val = _format_score(s.get("overall_score"))
            b_sem = f"{s.get('branch', 'CSE')} - S{s.get('semester', 6)}"
            attn_rows.append([
                Paragraph(_esc(s.get("usn") or "N/A"), styles["TableCellBold"]),
                Paragraph(_esc(s.get("student_name") or "Student"), styles["TableCell"]),
                Paragraph(_esc(b_sem), styles["TableCell"]),
                Paragraph(_esc(sc_val), styles["TableCellBold"]),
                Paragraph(_esc(s.get("reason") or "Declining trend or low accuracy."), styles["TableCell"]),
            ])

        attn_table = Table(attn_rows, colWidths=[85, 120, 75, 60, 200])
        attn_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_BG_SUBTLE),
            ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(attn_table)
        story.append(Spacer(1, 8))

    # 7. High-Performing Students for Academic Enrichment
    if report.high_performing_students:
        story.append(Paragraph("6. HIGH-PERFORMING COHORT (ACADEMIC ENRICHMENT)", styles["SectionHeader"]))
        high_rows = [
            [
                Paragraph("<b>USN</b>", styles["TableHeader"]),
                Paragraph("<b>Student Name</b>", styles["TableHeader"]),
                Paragraph("<b>Branch / Sem</b>", styles["TableHeader"]),
                Paragraph("<b>Score</b>", styles["TableHeader"]),
                Paragraph("<b>Enrichment Recommendation</b>", styles["TableHeader"]),
            ]
        ]
        for s in report.high_performing_students[:6]:
            sc_val = _format_score(s.get("overall_score"))
            b_sem = f"{s.get('branch', 'CSE')} - S{s.get('semester', 6)}"
            high_rows.append([
                Paragraph(_esc(s.get("usn") or "N/A"), styles["TableCellBold"]),
                Paragraph(_esc(s.get("student_name") or "Student"), styles["TableCell"]),
                Paragraph(_esc(b_sem), styles["TableCell"]),
                Paragraph(_esc(sc_val), styles["TableCellBold"]),
                Paragraph(_esc(s.get("enrichment_opportunity") or "Candidate for advanced research or peer mentorship."), styles["TableCell"]),
            ])

        high_table = Table(high_rows, colWidths=[85, 120, 75, 60, 200])
        high_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_BG_SUBTLE),
            ("BOX", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(high_table)
        story.append(Spacer(1, 8))

    story.append(Spacer(1, 4))
    # 8. Mandatory Non-Causal Safeguard Box
    story.append(KeepTogether([_build_observational_disclaimer(styles)]))

    # Build the document
    doc.build(story, canvasmaker=NumberedCanvas)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
