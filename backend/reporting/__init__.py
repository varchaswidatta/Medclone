"""
Reporting Module for MedViTV2 Clinical Decision-Support System.
Provides two-page PDF rendering, validation, report metadata schemas, and service orchestrators.
"""

from backend.reporting.schemas import ReportCreateRequest, ReportResponse, ReportDataModel, StageRoutingInfo
from backend.reporting.pdf_renderer import TwoPageReportRenderer
from backend.reporting.pdf_validator import PDFValidator, PDFValidationError
from backend.reporting.report_service import ReportService, report_service
from backend.reporting.report_generator import ClinicalReportGenerator

__all__ = [
    "ReportCreateRequest",
    "ReportResponse",
    "ReportDataModel",
    "StageRoutingInfo",
    "TwoPageReportRenderer",
    "PDFValidator",
    "PDFValidationError",
    "ReportService",
    "report_service",
    "ClinicalReportGenerator"
]
