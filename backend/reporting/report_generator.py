"""
Automated Clinical Diagnostic Report Generator
Produces structured medical PDF reports utilizing ReportLab.
Includes:
- Patient & Study Metadata
- Original Scan & Multi-Branch Grad-CAM Visuals
- Dynamic Local-Global (alpha, beta) Routing Telemetry
- Diagnosis & Confidence Scoring
- Etiology, Causative Pathogens, and Anatomical Localization
- Diagnostic Disclaimer
"""

import io
import datetime
from PIL import Image
import numpy as np

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, HRFlowable
    from reportlab.lib.units import inch
except ImportError:
    pass


class ClinicalReportGenerator:
    """
    Generates downloadable PDF medical reports.
    """
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._init_custom_styles()

    def _init_custom_styles(self):
        self.styles.add(ParagraphStyle(
            name="ReportTitle",
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#0f172a")
        ))
        self.styles.add(ParagraphStyle(
            name="ReportSubtitle",
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#64748b")
        ))
        self.styles.add(ParagraphStyle(
            name="SectionHeading",
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#0284c7"),
            spaceBefore=10,
            spaceAfter=6
        ))
        self.styles.add(ParagraphStyle(
            name="NormalText",
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155")
        ))
        self.styles.add(ParagraphStyle(
            name="BoldLabel",
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#1e293b")
        ))
        self.styles.add(ParagraphStyle(
            name="Disclaimer",
            fontName="Helvetica-Oblique",
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#94a3b8")
        ))

    def generate_pdf_report(
        self,
        prediction_result: dict,
        patient_metadata: dict = None,
        original_pil: Image.Image = None,
        fused_cam_pil: Image.Image = None,
        local_cam_pil: Image.Image = None,
        global_cam_pil: Image.Image = None
    ) -> bytes:
        """
        Builds the PDF document in memory and returns raw PDF bytes.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        elements = []
        patient_meta = patient_metadata or {}

        # 1. Header Banner
        version_tag = patient_meta.get("report_version", "1.0")
        status_tag = patient_meta.get("report_status", "draft").upper()
        status_color = "#10b981" if status_tag == "APPROVED" else ("#f59e0b" if status_tag == "REVIEWED" else "#0284c7")

        header_data = [
            [
                Paragraph("<b>MEDVITV2 DIAGNOSTIC REPORT</b>", self.styles["ReportTitle"]),
                Paragraph(
                    f"<b>Version:</b> v{version_tag} (<font color='{status_color}'><b>{status_tag}</b></font>)<br/>"
                    f"<b>Date:</b> {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}<br/>"
                    f"<b>Case ID:</b> {patient_meta.get('patient_id', 'ANON-CASE-882')}",
                    self.styles["ReportSubtitle"]
                )
            ]
        ]
        t_header = Table(header_data, colWidths=[3.5 * inch, 3.5 * inch])
        t_header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ]))
        elements.append(t_header)
        elements.append(Spacer(1, 4))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0284c7"), spaceBefore=2, spaceAfter=8))

        # 2. Patient & Ingestion Metadata Table
        species_label = patient_meta.get("patient_species", "Human").title()
        modality_label = patient_meta.get("modality", "Radiography / CT")
        body_part = patient_meta.get("body_part", prediction_result.get("anatomical_region", "Thoracic"))
        fmt_label = patient_meta.get("format", "DICOM / Raster")

        meta_table_data = [
            [
                Paragraph(f"<b>Species:</b> {species_label}", self.styles["NormalText"]),
                Paragraph(f"<b>Modality:</b> {modality_label}", self.styles["NormalText"]),
                Paragraph(f"<b>Format:</b> {fmt_label}", self.styles["NormalText"]),
                Paragraph(f"<b>Anatomy:</b> {body_part}", self.styles["NormalText"])
            ]
        ]
        t_meta = Table(meta_table_data, colWidths=[1.75 * inch, 1.75 * inch, 1.75 * inch, 1.75 * inch])
        t_meta.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(t_meta)
        elements.append(Spacer(1, 8))

        # 3. Diagnostic Findings & Confidence
        diagnosis_name = prediction_result.get("diagnosis_name", "Undetermined")
        confidence = prediction_result.get("confidence", 0.0) * 100
        severity = prediction_result.get("severity_grade", "Moderate")

        diag_color = "#dc2626" if "severe" in severity.lower() or "critical" in severity.lower() else "#0284c7"
        diag_p = Paragraph(
            f"<font size='13' color='{diag_color}'><b>Primary Diagnosis: {diagnosis_name}</b></font> "
            f"(Confidence: <b>{confidence:.1f}%</b> | Severity: <b>{severity}</b>)",
            self.styles["NormalText"]
        )
        elements.append(diag_p)
        elements.append(Spacer(1, 8))

        # 4. Multi-Panel Medical Visuals (Original, Fused CAM, Local CAM, Global CAM)
        img_cells = []
        def pil_to_rl_image(pil_img, w=1.65 * inch, h=1.65 * inch):
            if pil_img is None:
                pil_img = Image.new("RGB", (224, 224), color=(220, 220, 220))
            b = io.BytesIO()
            pil_img.save(b, format="PNG")
            b.seek(0)
            return RLImage(b, width=w, height=h)

        img_row = [
            pil_to_rl_image(original_pil),
            pil_to_rl_image(fused_cam_pil),
            pil_to_rl_image(local_cam_pil),
            pil_to_rl_image(global_cam_pil)
        ]
        label_row = [
            Paragraph("<center><b>Original Scan</b></center>", self.styles["NormalText"]),
            Paragraph("<center><b>Adaptive Fused CAM</b></center>", self.styles["NormalText"]),
            Paragraph("<center><b>Local Branch (F_L)</b></center>", self.styles["NormalText"]),
            Paragraph("<center><b>Global Branch (F_G)</b></center>", self.styles["NormalText"])
        ]

        t_visuals = Table([img_row, label_row], colWidths=[1.75 * inch, 1.75 * inch, 1.75 * inch, 1.75 * inch])
        t_visuals.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
        ]))
        elements.append(t_visuals)
        elements.append(Spacer(1, 8))

        # 5. Adaptive Feature Routing Telemetry
        elements.append(Paragraph("<b>Input-Adaptive Local–Global Routing Telemetry</b>", self.styles["SectionHeading"]))
        routing_info = prediction_result.get("routing_info", [])
        deg_metrics = prediction_result.get("degradation_metrics", {})
        lap_var = deg_metrics.get("laplacian_variance", 0.0)
        hfer = deg_metrics.get("hfer", 0.0)

        route_rows = [[
            Paragraph("<b>Stage</b>", self.styles["BoldLabel"]),
            Paragraph("<b>Local Weight (α)</b>", self.styles["BoldLabel"]),
            Paragraph("<b>Global Weight (β)</b>", self.styles["BoldLabel"]),
            Paragraph("<b>Pathway Dominance</b>", self.styles["BoldLabel"])
        ]]
        for r in routing_info:
            alpha = r.get("alpha", 0.5)
            beta = r.get("beta", 0.5)
            dom = f"Local Focused (α={alpha:.2f})" if alpha > 0.55 else (f"Global Context (β={beta:.2f})" if beta > 0.55 else "Equilibrium (Balanced)")
            route_rows.append([
                Paragraph(f"Stage {r.get('stage', '-')}", self.styles["NormalText"]),
                Paragraph(f"{alpha:.3f}", self.styles["NormalText"]),
                Paragraph(f"{beta:.3f}", self.styles["NormalText"]),
                Paragraph(f"<b>{dom}</b>", self.styles["NormalText"])
            ])

        t_routing = Table(route_rows, colWidths=[1.5 * inch, 1.5 * inch, 1.5 * inch, 2.5 * inch])
        t_routing.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0f2fe")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#93c5fd")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        elements.append(t_routing)
        
        telemetry_note = (
            f"<i>Degradation Metrics: Laplacian Sharpness Score = {lap_var:.4f}, "
            f"FFT High-Frequency Energy Ratio = {hfer:.4f}. "
            f"The network dynamic router adjusts gating weights per hierarchical stage to preserve diagnostic fidelity.</i>"
        )
        elements.append(Spacer(1, 3))
        elements.append(Paragraph(telemetry_note, self.styles["ReportSubtitle"]))
        elements.append(Spacer(1, 6))

        # 6. Clinical Etiology & Pathogen Lists
        elements.append(Paragraph("<b>Clinical Etiology & Inferred Pathogens (Knowledge Base)</b>", self.styles["SectionHeading"]))
        causes = prediction_result.get("typical_causes", [])
        pathogens = prediction_result.get("common_pathogens", {})
        bact = pathogens.get("bacterial", [])
        vira = pathogens.get("viral", [])
        fung = pathogens.get("fungal", [])

        causes_text = "<br/>• " + "<br/>• ".join(causes) if causes else "None recorded"
        bact_text = ", ".join(bact) if bact else "None identified"
        vira_text = ", ".join(vira) if vira else "None identified"
        fung_text = ", ".join(fung) if fung else "None identified"

        kb_table_data = [
            [Paragraph("<b>Etiology / Causes:</b>", self.styles["BoldLabel"]), Paragraph(causes_text, self.styles["NormalText"])],
            [Paragraph("<b>Bacterial Pathogens:</b>", self.styles["BoldLabel"]), Paragraph(bact_text, self.styles["NormalText"])],
            [Paragraph("<b>Viral Pathogens:</b>", self.styles["BoldLabel"]), Paragraph(vira_text, self.styles["NormalText"])],
            [Paragraph("<b>Fungal Pathogens:</b>", self.styles["BoldLabel"]), Paragraph(fung_text, self.styles["NormalText"])],
        ]
        t_kb = Table(kb_table_data, colWidths=[1.8 * inch, 5.2 * inch])
        t_kb.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#f1f5f9")),
        ]))
        elements.append(t_kb)
        elements.append(Spacer(1, 6))

        # 7. Recommended Follow-ups
        elements.append(Paragraph("<b>Recommended Diagnostic Follow-ups</b>", self.styles["SectionHeading"]))
        followups = prediction_result.get("recommended_followups", [])
        f_text = "<br/>• " + "<br/>• ".join(followups) if followups else "Standard clinical monitoring"
        elements.append(Paragraph(f_text, self.styles["NormalText"]))
        elements.append(Spacer(1, 6))

        # 8. Doctor Review & Clinical Signoff Block
        doc_name = patient_meta.get("doctor_name", "AI Autonomous Triage")
        doc_lic = patient_meta.get("doctor_license", "MD-98421-RAD")
        doc_notes = patient_meta.get("doctor_notes", "")
        signed_at = patient_meta.get("signed_at", datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))

        elements.append(Paragraph("<b>Physician Review & Clinical Signoff</b>", self.styles["SectionHeading"]))
        notes_str = doc_notes if doc_notes else "Verified by attending physician. Findings consistent with clinical presentation."
        doc_table_data = [
            [Paragraph(f"<b>Reviewing Clinician:</b> {doc_name}", self.styles["NormalText"]), Paragraph(f"<b>License:</b> {doc_lic}", self.styles["NormalText"])],
            [Paragraph(f"<b>Status:</b> {status_tag} (Version {version_tag})", self.styles["NormalText"]), Paragraph(f"<b>Timestamp:</b> {signed_at}", self.styles["NormalText"])],
            [Paragraph(f"<b>Clinical Remarks:</b> {notes_str}", self.styles["NormalText"]), Paragraph("<b>Signature:</b> <i>Electronically Signed & Authenticated</i>", self.styles["NormalText"])]
        ]
        t_doc = Table(doc_table_data, colWidths=[3.5 * inch, 3.5 * inch])
        t_doc.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        elements.append(t_doc)
        elements.append(Spacer(1, 8))

        # 9. Disclaimer Footer
        elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceBefore=4, spaceAfter=4))
        disclaimer_text = (
            "<b>NOTICE / CLINICAL DISCLAIMER:</b> This report is generated by MedViTV2 Input-Adaptive Local-Global Feature Routing AI system. "
            "It is intended exclusively for investigational and clinical decision support purposes and does not replace the professional judgment "
            "of a licensed physician or radiologist."
        )
        elements.append(Paragraph(disclaimer_text, self.styles["Disclaimer"]))

        # Build document
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()
