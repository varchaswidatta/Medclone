"""
SQLAlchemy ORM Declarative Models for MedViTV2 Clinical System.
Implements the 10 core entities approved in Phase 4 Database Design:
1. users
2. cases
3. uploads
4. predictions
5. routing_telemetry
6. quality_metrics
7. explanations
8. clinical_reports
9. doctor_feedback
10. audit_logs
"""

import uuid
import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, Text, DateTime, ForeignKey, JSON, Index
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def generate_uuid() -> str:
    """Generates standard UUIDv4 string representation"""
    return str(uuid.uuid4())


def utc_now() -> datetime.datetime:
    """Generates timezone-aware UTC datetime"""
    return datetime.datetime.now(datetime.timezone.utc)


# ==============================================================================
# 1. USER ENTITY
# ==============================================================================
class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=True)  # Nullable for local prototype / guest access
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="DOCTOR", nullable=False)  # DOCTOR, ADMIN, RESEARCHER
    license_number = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    cases = relationship("Case", back_populates="created_by_user", cascade="all, delete-orphan")
    reports = relationship("ClinicalReport", back_populates="signing_user")
    feedback = relationship("DoctorFeedback", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")

    def __repr__(self):
        return f"<User(id='{self.id}', username='{self.username}', role='{self.role}')>"


# ==============================================================================
# 2. CASE ENTITY (Clinical Study Registry)
# ==============================================================================
class Case(Base):
    __tablename__ = "cases"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    patient_synthetic_id = Column(String(100), index=True, nullable=False, default="ANON-CASE")
    patient_age = Column(Integer, nullable=True)
    patient_sex = Column(String(10), nullable=True)  # M, F, OTHER
    study_date = Column(DateTime, default=utc_now, nullable=False)
    modality = Column(String(100), default="Radiography", nullable=False)
    body_part = Column(String(100), default="Thorax", nullable=False)
    clinical_notes = Column(Text, nullable=True)
    status = Column(String(50), default="ACTIVE", index=True, nullable=False)  # ACTIVE, REVIEWED, ARCHIVED
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now, index=True, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    created_by_user = relationship("User", back_populates="cases")
    uploads = relationship("Upload", back_populates="case", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="case", cascade="all, delete-orphan")
    reports = relationship("ClinicalReport", back_populates="case", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Case(id='{self.id}', patient_id='{self.patient_synthetic_id}', status='{self.status}')>"


# ==============================================================================
# 3. UPLOAD ENTITY (Physical Image Ingestion Records)
# ==============================================================================
class Upload(Base):
    __tablename__ = "uploads"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=True)
    patient_id = Column(String(100), index=True, default="ANON-CASE")  # Backward-compatible convenience
    filename = Column(String(255), nullable=False)
    format = Column(String(50), default="PNG", nullable=False)  # DICOM, NIfTI, TIFF, PNG, JPEG
    species = Column(String(50), default="human", nullable=False)  # human, veterinary
    modality = Column(String(100), default="Radiography")
    body_part = Column(String(100), default="Thorax")
    file_path = Column(String(512), nullable=True)
    file_size_bytes = Column(Integer, default=0, nullable=False)
    sha256_hash = Column(String(64), nullable=True, index=True)
    mime_type = Column(String(100), default="image/png")
    is_dicom = Column(Boolean, default=False, nullable=False)
    dicom_metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=utc_now, index=True, nullable=False)

    # Relationships
    case = relationship("Case", back_populates="uploads")
    predictions = relationship("Prediction", back_populates="upload", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Upload(id='{self.id}', filename='{self.filename}', format='{self.format}')>"


# ==============================================================================
# 4. PREDICTION ENTITY (ML Inference Core Records)
# ==============================================================================
class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=True)
    upload_id = Column(String(36), ForeignKey("uploads.id", ondelete="CASCADE"), nullable=False)
    
    # Model Provenance
    model_name = Column(String(100), default="MedViTV2-Adaptive", nullable=False)
    model_version = Column(String(50), default="1.0.0", nullable=False)
    checkpoint_hash = Column(String(64), nullable=True)
    
    # Diagnostic Findings
    predicted_class = Column(Integer, nullable=False)  # Class index (0, 1, ...)
    diagnosis_name = Column(String(255), nullable=False)  # Human-readable diagnostic label
    confidence = Column(Float, nullable=False)  # Max Softmax probability [0..1]
    severity_grade = Column(String(100), default="Moderate", nullable=False)
    dominant_pathway = Column(String(100), default="Balanced", nullable=False)
    class_probabilities_json = Column(JSON, nullable=True)  # Full probability distribution vector
    inference_time_ms = Column(Float, default=0.0, nullable=False)
    
    # JSON payload caches for legacy backward-compatibility
    routing_weights_json = Column(JSON, nullable=True)
    degradation_metrics_json = Column(JSON, nullable=True)
    knowledge_base_json = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=utc_now, index=True, nullable=False)

    # Relationships
    case = relationship("Case", back_populates="predictions")
    upload = relationship("Upload", back_populates="predictions")
    routing_telemetry = relationship("RoutingTelemetry", back_populates="prediction", uselist=False, cascade="all, delete-orphan")
    quality_metrics = relationship("QualityMetric", back_populates="prediction", uselist=False, cascade="all, delete-orphan")
    explanations = relationship("Explanation", back_populates="prediction", uselist=False, cascade="all, delete-orphan")
    reports = relationship("ClinicalReport", back_populates="prediction", cascade="all, delete-orphan")
    feedback_entries = relationship("DoctorFeedback", back_populates="prediction", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Prediction(id='{self.id}', diagnosis='{self.diagnosis_name}', confidence={self.confidence:.4f})>"


# ==============================================================================
# 5. ROUTING TELEMETRY ENTITY (Adaptive Routing Feature Contributions)
# ==============================================================================
class RoutingTelemetry(Base):
    __tablename__ = "routing_telemetry"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    prediction_id = Column(String(36), ForeignKey("predictions.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Stage 4 / Final Effective Feature Contributions (alpha + beta = 1.0)
    alpha = Column(Float, nullable=False)  # Local DiNA feature weight
    beta = Column(Float, nullable=False)   # Global E-MHSA/KAN feature weight
    dominant_branch = Column(String(50), default="LOCAL_PREDOMINANT", nullable=False)
    routing_bias = Column(Float, default=0.0, nullable=False)  # alpha - beta
    per_stage_routing_json = Column(JSON, nullable=True)  # List of stage-wise [alpha, beta] dicts
    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    prediction = relationship("Prediction", back_populates="routing_telemetry")

    def __repr__(self):
        return f"<RoutingTelemetry(alpha={self.alpha:.4f}, beta={self.beta:.4f}, branch='{self.dominant_branch}')>"


# ==============================================================================
# 6. QUALITY METRICS ENTITY (Degradation & Physical Artifact Records)
# ==============================================================================
class QualityMetric(Base):
    __tablename__ = "quality_metrics"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    prediction_id = Column(String(36), ForeignKey("predictions.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    quality_norm = Column(Float, nullable=False)  # ||d||_2 degradation embedding norm
    laplacian_variance = Column(Float, nullable=False)  # Edge energy / Sharpness estimate
    hfer = Column(Float, nullable=False)  # 2D FFT High-Frequency Energy Ratio
    quality_flag = Column(String(50), default="OPTIMAL", nullable=False)  # OPTIMAL, BLURRED, DEGRADED
    metrics_summary_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    prediction = relationship("Prediction", back_populates="quality_metrics")

    def __repr__(self):
        return f"<QualityMetric(norm={self.quality_norm:.4f}, lap_var={self.laplacian_variance:.2f}, hfer={self.hfer:.4f})>"


# ==============================================================================
# 7. EXPLANATION ENTITY (Multi-Branch Grad-CAM Map References)
# ==============================================================================
class Explanation(Base):
    __tablename__ = "explanations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    prediction_id = Column(String(36), ForeignKey("predictions.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    method = Column(String(50), default="MultiBranchGradCAM", nullable=False)
    target_class_idx = Column(Integer, nullable=False)
    
    # Storage paths for Quad-CAM PNG files
    cam_input_path = Column(String(512), nullable=True)
    cam_local_path = Column(String(512), nullable=True)
    cam_global_path = Column(String(512), nullable=True)
    cam_fused_path = Column(String(512), nullable=True)
    colormap = Column(String(50), default="turbo", nullable=False)
    
    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    prediction = relationship("Prediction", back_populates="explanations")

    def __repr__(self):
        return f"<Explanation(prediction_id='{self.prediction_id}', method='{self.method}')>"


# ==============================================================================
# 8. CLINICAL REPORT ENTITY (Versioned PDF Document Index)
# ==============================================================================
class ClinicalReport(Base):
    __tablename__ = "clinical_reports"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    case_id = Column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=True)
    prediction_id = Column(String(36), ForeignKey("predictions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    version = Column(String(20), default="1.0", nullable=False)  # 1.0 (AI Draft), 1.1 (Doctor Edit), 2.0 (Approved)
    status = Column(String(50), default="draft", nullable=False)  # draft, reviewed, approved, amended
    
    doctor_name = Column(String(255), default="AI Autonomous Triage")
    doctor_license = Column(String(100), nullable=True)
    doctor_notes = Column(Text, nullable=True)
    
    final_diagnosis = Column(String(255), nullable=False)
    final_severity = Column(String(100), default="Moderate")
    
    pdf_path = Column(String(512), nullable=True)
    file_size_bytes = Column(Integer, default=0)
    sha256_checksum = Column(String(64), nullable=True)
    
    email_dispatched = Column(Boolean, default=False)
    email_recipient = Column(String(255), nullable=True)
    
    signed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now, index=True, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    case = relationship("Case", back_populates="reports")
    prediction = relationship("Prediction", back_populates="reports")
    signing_user = relationship("User", back_populates="reports")
    feedback = relationship("DoctorFeedback", back_populates="report", uselist=False)

    def __repr__(self):
        return f"<ClinicalReport(id='{self.id}', version='{self.version}', status='{self.status}')>"


# ==============================================================================
# 9. DOCTOR FEEDBACK ENTITY (Clinician Review & Rating Records)
# ==============================================================================
class DoctorFeedback(Base):
    __tablename__ = "doctor_feedback"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    report_id = Column(String(36), ForeignKey("clinical_reports.id", ondelete="SET NULL"), nullable=True)
    prediction_id = Column(String(36), ForeignKey("predictions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    doctor_name = Column(String(255), default="Reviewing Physician", nullable=False)
    agrees_with_ai = Column(Boolean, default=True, nullable=False)
    diagnostic_accuracy_rating = Column(Integer, default=5)  # 1 to 5 stars
    localization_rating = Column(Integer, default=5)         # Grad-CAM heatmap quality (1 to 5)
    routing_utility_rating = Column(Integer, default=5)      # alpha/beta routing utility (1 to 5)
    
    clinical_comments = Column(Text, nullable=True)
    corrected_diagnosis = Column(String(255), nullable=True)
    
    created_at = Column(DateTime, default=utc_now, index=True, nullable=False)

    # Relationships
    prediction = relationship("Prediction", back_populates="feedback_entries")
    report = relationship("ClinicalReport", back_populates="feedback")
    user = relationship("User", back_populates="feedback")

    def __repr__(self):
        return f"<DoctorFeedback(id='{self.id}', doctor='{self.doctor_name}', agrees={self.agrees_with_ai})>"


# ==============================================================================
# 10. AUDIT LOG ENTITY (Immutable Security & System Event Trail)
# ==============================================================================
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(100), nullable=False, index=True)  # CASE_CREATED, ANALYSIS_EXECUTED, REPORT_GENERATED, etc.
    resource_type = Column(String(50), nullable=False)        # CASE, UPLOAD, PREDICTION, REPORT, AUTH
    resource_id = Column(String(36), nullable=True, index=True)
    details_json = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)            # IPv4 or IPv6
    timestamp = Column(DateTime, default=utc_now, index=True, nullable=False)

    # Relationships
    user = relationship("User", back_populates="audit_logs")

    def __repr__(self):
        return f"<AuditLog(action='{self.action}', resource='{self.resource_type}:{self.resource_id}', timestamp='{self.timestamp}')>"


# Optimization Indexes
Index("ix_case_status_date", Case.status, Case.created_at)
Index("ix_prediction_model_hash", Prediction.model_name, Prediction.checkpoint_hash)
Index("ix_report_case_version", ClinicalReport.case_id, ClinicalReport.version)
Index("ix_audit_action_time", AuditLog.action, AuditLog.timestamp)
