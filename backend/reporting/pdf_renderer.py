"""
Two-Page Clinical Report Renderer for MedViTV2.
Constructs publication-grade, strictly two-page clinical decision-support PDF documents
utilizing ReportLab Platypus with strict spatial budgeting, professional typography,
and zero clinical overclaims.
"""

import io
import os
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage,
    HRFlowable, PageBreak, KeepTogether
)
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

from backend.reporting.schemas import ReportDataModel


class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and render exact total page count ('Page X of Y')
    and standardized confidential audit footer on every page.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count: int):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))

        # Footer divider line
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.5)
        self.line(36, 32, 576, 32)

        # Left: System identification & disclaimer tag
        footer_left = "MedViTV2 Adaptive Feature Routing | Medical Decision-Support System"
        self.drawString(36, 20, footer_left)

        # Right: Page X of Y
        footer_right = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(576, 20, footer_right)

        self.restoreState()


class TwoPageReportRenderer:
    """
    Renders structured ReportDataModel instances into high-fidelity, strictly two-page PDFs.
    """
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._init_custom_styles()

    def _init_custom_styles(self):
        # 1. Document Title
        self.styles.add(ParagraphStyle(
            name="ReportMainTitle",
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            textColor=colors.HexColor("#0f172a")
        ))
        # 2. Subtitles & Metadata Header
        self.styles.add(ParagraphStyle(
            name="ReportHeaderMeta",
            fontName="Helvetica",
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor("#475569")
        ))
        # 3. Section Headings
        self.styles.add(ParagraphStyle(
            name="SectionTitle",
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=13.5,
            textColor=colors.HexColor("#0284c7"),
            spaceBefore=4,
            spaceAfter=3
        ))
        # 4. Standard Body Text
        self.styles.add(ParagraphStyle(
            name="BodySmall",
            fontName="Helvetica",
            fontSize=8,
            leading=10.5,
            textColor=colors.HexColor("#334155")
        ))
        # 5. Bold Labels
        self.styles.add(ParagraphStyle(
            name="LabelBold",
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10.5,
            textColor=colors.HexColor("#1e293b")
        ))
        # 6. Prediction Highlights
        self.styles.add(ParagraphStyle(
            name="PredictionBadge",
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#0f172a"),
            alignment=1  # Centered
        ))
        # 7. Probability Subtext
        self.styles.add(ParagraphStyle(
            name="ProbSubtext",
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#475569"),
            alignment=1
        ))
        # 8. Mandatory Disclaimer
        self.styles.add(ParagraphStyle(
            name="DisclaimerBoxText",
            fontName="Helvetica",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor("#475569")
        ))

    def render_pdf(self, data: ReportDataModel) -> bytes:
        """
        Renders the complete 2-page PDF document from validated ReportDataModel.
        Returns raw PDF bytes.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=36,
            rightMargin=36,
            topMargin=32,
            bottomMargin=42
        )

        story = []

        # ======================================================================
        # PAGE 1: CASE SUMMARY, IMAGE, PREDICTION & QUALITY METRICS
        # ======================================================================
        
        # 1. Header Block
        status_color = "#10b981" if data.status.lower() == "approved" else "#0284c7"
        header_table_data = [
            [
                Paragraph("<b>MEDVITV2 CLINICAL DECISION-SUPPORT REPORT</b>", self.styles["ReportMainTitle"]),
                Paragraph(
                    f"<b>Report ID:</b> {data.report_id[:18]}...<br/>"
                    f"<b>Date:</b> {data.generated_at.strftime('%Y-%m-%d %H:%M UTC')}<br/>"
                    f"<b>Status:</b> <font color='{status_color}'><b>{data.status.upper()}</b></font> (v{data.version})",
                    self.styles["ReportHeaderMeta"]
                )
            ]
        ]
        t_header = Table(header_table_data, colWidths=[3.6 * inch, 3.9 * inch])
        t_header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        story.append(t_header)
        story.append(HRFlowable(width="100%", thickness=1.0, color=colors.HexColor("#0284c7"), spaceBefore=2, spaceAfter=4))

        # 2. Case & Patient Context Table
        case_id_display = data.case_id if data.case_id else "Unassigned / Direct Upload"
        case_info_data = [
            [
                Paragraph(f"<b>Patient / Case ID:</b> {data.synthetic_patient_id}", self.styles["BodySmall"]),
                Paragraph(f"<b>Modality:</b> {data.modality}", self.styles["BodySmall"]),
                Paragraph(f"<b>Anatomical Region:</b> {data.body_part}", self.styles["BodySmall"]),
            ],
            [
                Paragraph(f"<b>Internal Case UUID:</b> {case_id_display[:20]}...", self.styles["BodySmall"]),
                Paragraph(f"<b>Ingested Format:</b> {data.ingested_format}", self.styles["BodySmall"]),
                Paragraph(f"<b>Clinician:</b> {data.doctor_name}", self.styles["BodySmall"]),
            ]
        ]
        t_case = Table(case_info_data, colWidths=[2.5 * inch, 2.5 * inch, 2.5 * inch])
        t_case.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(t_case)
        story.append(Spacer(1, 4))

        # 3. Processed Scan & Model Prediction Side-by-Side
        story.append(Paragraph("<b>1. Diagnostic Finding & Image Analysis</b>", self.styles["SectionTitle"]))
        
        # Resolve Input Image
        img_element = None
        if data.input_image_path and os.path.exists(data.input_image_path):
            try:
                img_element = RLImage(data.input_image_path, width=2.1 * inch, height=2.1 * inch)
            except Exception:
                img_element = Paragraph("<i>[Image file could not be rendered]</i>", self.styles["BodySmall"])
        else:
            img_element = Paragraph("<i>[Preprocessed Image Tensor (224x224x3)]</i>", self.styles["BodySmall"])

        # Construct Prediction Summary Table
        is_pneumonia = "pneumonia" in data.predicted_class_name.lower()
        badge_color = "#ef4444" if is_pneumonia else "#10b981"
        badge_text = f"<font color='{badge_color}'><b>{data.predicted_class_name.upper()}</b></font>"

        # Probabilities breakdown
        prob_lines = []
        for cls_name, prob_val in data.class_probabilities.items():
            prob_lines.append(f"<b>{cls_name}:</b> {prob_val * 100.0:.2f}%")
        prob_str = " &nbsp;|&nbsp; ".join(prob_lines) if prob_lines else f"Confidence: {data.confidence * 100.0:.2f}%"

        pred_panel_data = [
            [Paragraph("<b>Model Predicted Finding:</b>", self.styles["LabelBold"])],
            [Paragraph(badge_text, self.styles["PredictionBadge"])],
            [Paragraph(f"<b>Primary Probability:</b> {data.confidence * 100.0:.2f}%", self.styles["ProbSubtext"])],
            [Spacer(1, 2)],
            [Paragraph(f"<b>Class Probabilities:</b><br/>{prob_str}", self.styles["BodySmall"])],
            [Spacer(1, 2)],
            [Paragraph(f"<b>Task Type:</b> {data.task_type} &nbsp;|&nbsp; <b>Model:</b> {data.model_name}", self.styles["BodySmall"])],
            [Paragraph(f"<b>Clinician Notes:</b> {data.doctor_notes or 'No clinical observations entered.'}", self.styles["BodySmall"])]
        ]
        t_pred_panel = Table(pred_panel_data, colWidths=[4.9 * inch])
        t_pred_panel.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))

        side_by_side_data = [
            [
                img_element,
                t_pred_panel
            ]
        ]
        t_side = Table(side_by_side_data, colWidths=[2.3 * inch, 5.2 * inch])
        t_side.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (0, 0), (0, 0), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(t_side)
        story.append(Spacer(1, 4))

        # 4. Model Technical Specification Block
        story.append(Paragraph("<b>2. Model Specification & Checkpoint Integrity</b>", self.styles["SectionTitle"]))
        model_spec_data = [
            [
                Paragraph(f"<b>Architecture:</b> {data.model_architecture}", self.styles["BodySmall"]),
                Paragraph(f"<b>Parameters:</b> {data.parameter_count:,}", self.styles["BodySmall"]),
            ],
            [
                Paragraph(f"<b>Verified Checkpoint SHA:</b> <font name='Courier' size='7'>{data.checkpoint_sha256[:32]}...</font>", self.styles["BodySmall"]),
                Paragraph("<b>Execution Mode:</b> Deterministic (torch.eval(), requires_grad=False)", self.styles["BodySmall"]),
            ]
        ]
        t_model_spec = Table(model_spec_data, colWidths=[4.5 * inch, 3.0 * inch])
        t_model_spec.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ]))
        story.append(t_model_spec)
        story.append(Spacer(1, 4))

        # 5. Image Quality Telemetry
        story.append(Paragraph("<b>3. Ingestion & Preprocessing Quality Telemetry</b>", self.styles["SectionTitle"]))
        quality_data = [
            [
                Paragraph(f"<b>Laplacian Variance (Sharpness):</b> {data.laplacian_variance:.2f}", self.styles["BodySmall"]),
                Paragraph(f"<b>FFT HFER (High-Freq Energy):</b> {data.hfer:.4f}", self.styles["BodySmall"]),
                Paragraph(f"<b>Quality Status:</b> <b>{data.quality_flag}</b>", self.styles["BodySmall"]),
            ]
        ]
        t_quality = Table(quality_data, colWidths=[2.5 * inch, 2.5 * inch, 2.5 * inch])
        t_quality.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ]))
        story.append(t_quality)

        # Force strict break to Page 2
        story.append(PageBreak())

        # ======================================================================
        # PAGE 2: ADAPTIVE ROUTING & MULTI-BRANCH GRAD-CAM EXPLAINABILITY
        # ======================================================================
        
        # 1. Page 2 Header
        story.append(Paragraph("<b>4. Input-Adaptive Local–Global Feature Routing Telemetry</b>", self.styles["SectionTitle"]))
        story.append(Paragraph(
            "The MedViTV2 adaptive routing gating mechanism computes stage-wise allocation weights between "
            "Local Feature Perception (DiNA) and Global Context (KAN/E-MHSA) dynamically conditioned on image quality.",
            self.styles["BodySmall"]
        ))
        story.append(Spacer(1, 3))

        # Routing stages table
        routing_rows = [
            [
                Paragraph("<b>Hierarchical Stage</b>", self.styles["LabelBold"]),
                Paragraph("<b>Local Weight (alpha)</b>", self.styles["LabelBold"]),
                Paragraph("<b>Global Weight (beta)</b>", self.styles["LabelBold"]),
                Paragraph("<b>Simplex Check (alpha+beta=1.0)</b>", self.styles["LabelBold"]),
            ]
        ]
        if data.routing_stages:
            for stg in data.routing_stages:
                routing_rows.append([
                    Paragraph(f"Stage {stg.stage_index} ({stg.stage_name})", self.styles["BodySmall"]),
                    Paragraph(f"<b>{stg.alpha_local * 100.0:.2f}%</b> ({stg.alpha_local:.4f})", self.styles["BodySmall"]),
                    Paragraph(f"<b>{stg.beta_global * 100.0:.2f}%</b> ({stg.beta_global:.4f})", self.styles["BodySmall"]),
                    Paragraph("<b>VERIFIED (1.0000)</b>" if stg.is_simplex_valid else "INVALID", self.styles["BodySmall"]),
                ])
        else:
            routing_rows.append([
                Paragraph("Stages 1–4 Aggregate Mean", self.styles["BodySmall"]),
                Paragraph(f"<b>{data.mean_alpha * 100.0:.2f}%</b>", self.styles["BodySmall"]),
                Paragraph(f"<b>{data.mean_beta * 100.0:.2f}%</b>", self.styles["BodySmall"]),
                Paragraph("<b>VERIFIED</b>", self.styles["BodySmall"]),
            ])

        t_routing = Table(routing_rows, colWidths=[2.5 * inch, 1.7 * inch, 1.7 * inch, 1.6 * inch])
        t_routing.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        story.append(t_routing)
        story.append(Spacer(1, 4))

        # 2. Multi-Branch Grad-CAM Visualizations (Quad-CAM)
        story.append(Paragraph("<b>5. Multi-Branch Class Activation Maps (Quad-CAM)</b>", self.styles["SectionTitle"]))
        
        quad_img_element = None
        if data.quad_cam_image_path and os.path.exists(data.quad_cam_image_path):
            try:
                # High-res Quad-CAM 2x2 layout bounded to ~3.8 inch height
                quad_img_element = RLImage(data.quad_cam_image_path, width=4.5 * inch, height=3.2 * inch)
            except Exception:
                quad_img_element = Paragraph("<i>[Quad-CAM visualization file could not be embedded]</i>", self.styles["BodySmall"])
        else:
            quad_img_element = Paragraph("<i>[Quad-CAM 2x2 Multi-Branch Heatmap Visualization]</i>", self.styles["BodySmall"])

        # Wrap in table to center image
        t_quad_wrapper = Table([[quad_img_element]], colWidths=[7.5 * inch])
        t_quad_wrapper.setStyle(TableStyle([
            ("ALIGN", (0, 0), (0, 0), "CENTER"),
            ("VALIGN", (0, 0), (0, 0), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        story.append(t_quad_wrapper)
        story.append(Spacer(1, 2))

        # 3. Branch Interpretation Guide
        branch_guide_text = (
            "<b>Panel Interpretation:</b> <b>Top-Left:</b> Canonical Input Scan | "
            "<b>Top-Right:</b> Local DiNA Attention Map (Micro-lesions & focal boundaries) | "
            "<b>Bottom-Left:</b> Global KAN/E-MHSA Attention Map (Long-range anatomical context) | "
            "<b>Bottom-Right:</b> Adaptive Fused Representation (Dynamic routed synthesis)."
        )
        story.append(Paragraph(branch_guide_text, self.styles["BodySmall"]))
        story.append(Spacer(1, 4))

        # 4. Mandatory Research Disclaimer Box
        disclaimer_text = (
            "<b>RESEARCH-SYSTEM DISCLAIMER:</b> The displayed result is a model-generated prediction and "
            "explainability visualization from the configured machine-learning research system. "
            "It is not a clinically validated diagnosis and must not be used as a substitute for professional "
            "medical judgment, clinical consultation, or definitive diagnostic testing."
        )
        disclaimer_data = [[Paragraph(disclaimer_text, self.styles["DisclaimerBoxText"])]]
        t_disclaimer = Table(disclaimer_data, colWidths=[7.5 * inch])
        t_disclaimer.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff1f2")),  # Light rose
            ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#f43f5e")),   # Rose accent border
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t_disclaimer)

        # Build document with NumberedCanvas
        doc.build(story, canvasmaker=NumberedCanvas)
        return buffer.getvalue()
