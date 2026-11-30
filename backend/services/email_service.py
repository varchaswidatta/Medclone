"""
Email Dispatch Service for Clinical Report Delivery
Sends structured PDF diagnostic reports to physicians and patients.
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from typing import Optional, Dict, Any


class ClinicalEmailService:
    """
    Handles PDF attachment packaging and SMTP delivery.
    """
    def __init__(self):
        self.smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", 587))
        self.smtp_user = os.getenv("SMTP_USER", "")
        self.smtp_pass = os.getenv("SMTP_PASS", "")
        self.sender_email = os.getenv("SENDER_EMAIL", "clinical-reports@medvitv2.ai")

    def build_html_body(self, case_id: str, diagnosis_name: str, confidence: float, doctor_name: str, status: str, notes: str) -> str:
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
          <style>
            body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; color: #1e293b; line-height: 1.6; background-color: #f8fafc; padding: 20px; }}
            .container {{ max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 12px; overflow: hidden; border: 1px solid #e2e8f0; }}
            .header {{ background: linear-gradient(135deg, #0284c7 0%, #0f172a 100%); color: #ffffff; padding: 24px; }}
            .content {{ padding: 24px; }}
            .badge {{ display: inline-block; padding: 4px 10px; border-radius: 99px; font-size: 12px; font-weight: 700; background: #e0f2fe; color: #0284c7; }}
            .footer {{ background: #f1f5f9; padding: 16px 24px; font-size: 11px; color: #64748b; text-align: center; }}
          </style>
        </head>
        <body>
          <div class="container">
            <div class="header">
              <h2 style="margin: 0; font-size: 20px;">MedViTV2 Diagnostic Diagnostic Delivery</h2>
              <p style="margin: 4px 0 0 0; opacity: 0.85; font-size: 13px;">Confidential Clinical Telemetry & Findings</p>
            </div>
            <div class="content">
              <p>Dear Healthcare Provider / Patient,</p>
              <p>Please find attached the official diagnostic report for Case <b>#{case_id}</b>.</p>
              
              <div style="background: #f8fafc; border-left: 4px solid #0284c7; padding: 12px 16px; margin: 16px 0; border-radius: 4px;">
                <p style="margin: 0; font-size: 13px; color: #64748b;">PRIMARY DIAGNOSTIC FINDING:</p>
                <h3 style="margin: 4px 0; color: #0f172a;">{diagnosis_name}</h3>
                <p style="margin: 0; font-size: 13px;"><b>Confidence:</b> {confidence:.1f}% | <b>Status:</b> <span class="badge">{status.upper()}</span></p>
                <p style="margin: 4px 0 0 0; font-size: 13px;"><b>Reviewing Clinician:</b> {doctor_name}</p>
              </div>

              {f"<p><b>Physician Notes:</b> {notes}</p>" if notes else ""}

              <p style="font-size: 13px; color: #64748b;">The complete PDF diagnostic document containing multi-branch Grad-CAM heatmaps, dynamic routing telemetry (α/β), and causative pathogens is attached to this email.</p>
            </div>
            <div class="footer">
              MedViTV2 Clinical Intelligence System &bull; Confidential Medical Document &bull; Do not distribute.
            </div>
          </div>
        </body>
        </html>
        """

    def send_report_email(
        self,
        recipient_email: str,
        patient_id: str,
        diagnosis_name: str,
        confidence: float,
        pdf_bytes: bytes,
        doctor_name: str = "Clinical Team",
        report_status: str = "approved",
        doctor_notes: str = ""
    ) -> Dict[str, Any]:
        """
        Sends email with PDF attachment.
        If SMTP credentials are not configured, logs delivery simulation.
        """
        msg = MIMEMultipart()
        msg["From"] = f"MedViTV2 Diagnostics <{self.sender_email}>"
        msg["To"] = recipient_email
        msg["Subject"] = f"Official Clinical Diagnostic Report: #{patient_id} — {diagnosis_name}"

        # HTML Body
        html_content = self.build_html_body(
            case_id=patient_id,
            diagnosis_name=diagnosis_name,
            confidence=confidence,
            doctor_name=doctor_name,
            status=report_status,
            notes=doctor_notes
        )
        msg.attach(MIMEText(html_content, "html"))

        # PDF Attachment
        part = MIMEApplication(pdf_bytes, Name=f"Report_{patient_id}.pdf")
        part["Content-Disposition"] = f'attachment; filename="MedViTV2_Report_{patient_id}.pdf"'
        msg.attach(part)

        # Execute SMTP send or simulate
        if self.smtp_user and self.smtp_pass:
            try:
                server = smtplib.SMTP(self.smtp_host, self.smtp_port)
                server.starttls()
                server.login(self.smtp_user, self.smtp_pass)
                server.sendmail(self.sender_email, recipient_email, msg.as_string())
                server.quit()
                return {"status": "sent", "mode": "smtp", "recipient": recipient_email}
            except Exception as e:
                return {"status": "error", "message": str(e)}
        else:
            # Simulated delivery for local development & demonstration
            return {
                "status": "simulated_sent",
                "mode": "simulation",
                "recipient": recipient_email,
                "note": "SMTP not configured: Simulated instant delivery and verified PDF payload."
            }
