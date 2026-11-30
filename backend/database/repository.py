"""
Repository & Data-Access Layer for MedViTV2 Clinical Platform.
Provides clean, type-hinted CRUD operations for all 10 domain entities.
"""

import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session, joinedload
from backend.database.models import (
    User, Case, Upload, Prediction, RoutingTelemetry,
    QualityMetric, Explanation, ClinicalReport, DoctorFeedback, AuditLog
)


# ==============================================================================
# 1. USER REPOSITORY
# ==============================================================================
class UserRepository:
    @staticmethod
    def get_by_id(db: Session, user_id: str) -> Optional[User]:
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def get_by_username(db: Session, username: str) -> Optional[User]:
        return db.query(User).filter(User.username == username).first()

    @staticmethod
    def create(db: Session, username: str, email: str, full_name: str, role: str = "DOCTOR", hashed_password: str = None, license_number: str = None) -> User:
        user = User(
            username=username,
            email=email,
            full_name=full_name,
            role=role,
            hashed_password=hashed_password,
            license_number=license_number
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


# ==============================================================================
# 2. CASE REPOSITORY
# ==============================================================================
class CaseRepository:
    @staticmethod
    def get_by_id(db: Session, case_id: str) -> Optional[Case]:
        return db.query(Case).options(
            joinedload(Case.uploads),
            joinedload(Case.predictions),
            joinedload(Case.reports)
        ).filter(Case.id == case_id).first()

    @staticmethod
    def list_cases(db: Session, status: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[Case]:
        query = db.query(Case).order_by(Case.created_at.desc())
        if status:
            query = query.filter(Case.status == status)
        return query.offset(offset).limit(limit).all()

    @staticmethod
    def create(
        db: Session,
        patient_synthetic_id: str = "ANON-CASE",
        modality: str = "Radiography",
        body_part: str = "Thorax",
        patient_age: Optional[int] = None,
        patient_sex: Optional[str] = None,
        clinical_notes: Optional[str] = None,
        created_by: Optional[str] = None
    ) -> Case:
        case = Case(
            patient_synthetic_id=patient_synthetic_id,
            modality=modality,
            body_part=body_part,
            patient_age=patient_age,
            patient_sex=patient_sex,
            clinical_notes=clinical_notes,
            created_by=created_by,
            status="ACTIVE"
        )
        db.add(case)
        db.commit()
        db.refresh(case)
        return case

    @staticmethod
    def update_status(db: Session, case_id: str, new_status: str) -> Optional[Case]:
        case = db.query(Case).filter(Case.id == case_id).first()
        if case:
            case.status = new_status
            db.commit()
            db.refresh(case)
        return case


# ==============================================================================
# 3. UPLOAD REPOSITORY
# ==============================================================================
class UploadRepository:
    @staticmethod
    def get_by_id(db: Session, upload_id: str) -> Optional[Upload]:
        return db.query(Upload).options(joinedload(Upload.predictions)).filter(Upload.id == upload_id).first()

    @staticmethod
    def create(
        db: Session,
        filename: str,
        case_id: Optional[str] = None,
        patient_id: str = "ANON-CASE",
        format_str: str = "PNG",
        species: str = "human",
        modality: str = "Radiography",
        body_part: str = "Thorax",
        file_path: Optional[str] = None,
        file_size_bytes: int = 0,
        sha256_hash: Optional[str] = None,
        mime_type: str = "image/png",
        is_dicom: bool = False,
        dicom_metadata: Optional[Dict[str, Any]] = None
    ) -> Upload:
        upload = Upload(
            case_id=case_id,
            patient_id=patient_id,
            filename=filename,
            format=format_str,
            species=species,
            modality=modality,
            body_part=body_part,
            file_path=file_path,
            file_size_bytes=file_size_bytes,
            sha256_hash=sha256_hash,
            mime_type=mime_type,
            is_dicom=is_dicom,
            dicom_metadata_json=dicom_metadata
        )
        db.add(upload)
        db.commit()
        db.refresh(upload)
        return upload


# ==============================================================================
# 4. PREDICTION REPOSITORY
# ==============================================================================
class PredictionRepository:
    @staticmethod
    def get_by_id(db: Session, prediction_id: str) -> Optional[Prediction]:
        return db.query(Prediction).options(
            joinedload(Prediction.routing_telemetry),
            joinedload(Prediction.quality_metrics),
            joinedload(Prediction.explanations),
            joinedload(Prediction.reports),
            joinedload(Prediction.feedback_entries)
        ).filter(Prediction.id == prediction_id).first()

    @staticmethod
    def create(
        db: Session,
        upload_id: str,
        predicted_class: int,
        diagnosis_name: str,
        confidence: float,
        case_id: Optional[str] = None,
        model_name: str = "MedViTV2-Adaptive",
        model_version: str = "1.0.0",
        checkpoint_hash: Optional[str] = None,
        severity_grade: str = "Moderate",
        dominant_pathway: str = "Balanced",
        class_probabilities: Optional[Dict[str, float]] = None,
        inference_time_ms: float = 0.0,
        routing_weights: Optional[List[Any]] = None,
        degradation_metrics: Optional[Dict[str, Any]] = None,
        knowledge_base: Optional[Dict[str, Any]] = None
    ) -> Prediction:
        pred = Prediction(
            case_id=case_id,
            upload_id=upload_id,
            model_name=model_name,
            model_version=model_version,
            checkpoint_hash=checkpoint_hash,
            predicted_class=predicted_class,
            diagnosis_name=diagnosis_name,
            confidence=confidence,
            severity_grade=severity_grade,
            dominant_pathway=dominant_pathway,
            class_probabilities_json=class_probabilities,
            inference_time_ms=inference_time_ms,
            routing_weights_json=routing_weights,
            degradation_metrics_json=degradation_metrics,
            knowledge_base_json=knowledge_base
        )
        db.add(pred)
        db.commit()
        db.refresh(pred)
        return pred


# ==============================================================================
# 5. ROUTING TELEMETRY REPOSITORY
# ==============================================================================
class TelemetryRepository:
    @staticmethod
    def create(
        db: Session,
        prediction_id: str,
        alpha: float,
        beta: float,
        dominant_branch: str = "LOCAL_PREDOMINANT",
        routing_bias: float = 0.0,
        per_stage_routing: Optional[List[Dict[str, Any]]] = None
    ) -> RoutingTelemetry:
        telemetry = RoutingTelemetry(
            prediction_id=prediction_id,
            alpha=alpha,
            beta=beta,
            dominant_branch=dominant_branch,
            routing_bias=routing_bias,
            per_stage_routing_json=per_stage_routing
        )
        db.add(telemetry)
        db.commit()
        db.refresh(telemetry)
        return telemetry


# ==============================================================================
# 6. QUALITY METRIC REPOSITORY
# ==============================================================================
class QualityRepository:
    @staticmethod
    def create(
        db: Session,
        prediction_id: str,
        quality_norm: float,
        laplacian_variance: float,
        hfer: float,
        quality_flag: str = "OPTIMAL",
        summary_json: Optional[Dict[str, Any]] = None
    ) -> QualityMetric:
        quality = QualityMetric(
            prediction_id=prediction_id,
            quality_norm=quality_norm,
            laplacian_variance=laplacian_variance,
            hfer=hfer,
            quality_flag=quality_flag,
            metrics_summary_json=summary_json
        )
        db.add(quality)
        db.commit()
        db.refresh(quality)
        return quality


# ==============================================================================
# 7. EXPLANATION REPOSITORY
# ==============================================================================
class ExplanationRepository:
    @staticmethod
    def create(
        db: Session,
        prediction_id: str,
        target_class_idx: int,
        cam_input_path: Optional[str] = None,
        cam_local_path: Optional[str] = None,
        cam_global_path: Optional[str] = None,
        cam_fused_path: Optional[str] = None,
        colormap: str = "turbo"
    ) -> Explanation:
        explanation = Explanation(
            prediction_id=prediction_id,
            target_class_idx=target_class_idx,
            cam_input_path=cam_input_path,
            cam_local_path=cam_local_path,
            cam_global_path=cam_global_path,
            cam_fused_path=cam_fused_path,
            colormap=colormap
        )
        db.add(explanation)
        db.commit()
        db.refresh(explanation)
        return explanation


# ==============================================================================
# 8. REPORT REPOSITORY
# ==============================================================================
class ReportRepository:
    @staticmethod
    def get_by_id(db: Session, report_id: str) -> Optional[ClinicalReport]:
        return db.query(ClinicalReport).filter(ClinicalReport.id == report_id).first()

    @staticmethod
    def create_version(
        db: Session,
        prediction_id: str,
        final_diagnosis: str,
        case_id: Optional[str] = None,
        user_id: Optional[str] = None,
        doctor_name: str = "AI Autonomous Triage",
        doctor_license: Optional[str] = None,
        doctor_notes: Optional[str] = None,
        final_severity: str = "Moderate",
        status: str = "draft",
        version: str = "1.0",
        pdf_path: Optional[str] = None,
        file_size_bytes: int = 0,
        sha256_checksum: Optional[str] = None
    ) -> ClinicalReport:
        report = ClinicalReport(
            case_id=case_id,
            prediction_id=prediction_id,
            user_id=user_id,
            version=version,
            status=status,
            doctor_name=doctor_name,
            doctor_license=doctor_license,
            doctor_notes=doctor_notes,
            final_diagnosis=final_diagnosis,
            final_severity=final_severity,
            pdf_path=pdf_path,
            file_size_bytes=file_size_bytes,
            sha256_checksum=sha256_checksum,
            signed_at=datetime.datetime.now(datetime.timezone.utc) if status == "approved" else None
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report


# ==============================================================================
# 9. DOCTOR FEEDBACK REPOSITORY
# ==============================================================================
class FeedbackRepository:
    @staticmethod
    def create(
        db: Session,
        prediction_id: str,
        doctor_name: str,
        agrees_with_ai: bool,
        accuracy_rating: int = 5,
        localization_rating: int = 5,
        routing_rating: int = 5,
        clinical_comments: Optional[str] = None,
        corrected_diagnosis: Optional[str] = None,
        user_id: Optional[str] = None,
        report_id: Optional[str] = None
    ) -> DoctorFeedback:
        fb = DoctorFeedback(
            prediction_id=prediction_id,
            report_id=report_id,
            user_id=user_id,
            doctor_name=doctor_name,
            agrees_with_ai=agrees_with_ai,
            diagnostic_accuracy_rating=accuracy_rating,
            localization_rating=localization_rating,
            routing_utility_rating=routing_rating,
            clinical_comments=clinical_comments,
            corrected_diagnosis=corrected_diagnosis
        )
        db.add(fb)
        db.commit()
        db.refresh(fb)
        return fb


# ==============================================================================
# 10. AUDIT LOG REPOSITORY
# ==============================================================================
class AuditRepository:
    @staticmethod
    def log_event(
        db: Session,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        user_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None
    ) -> AuditLog:
        log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details_json=details,
            ip_address=ip_address
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    @staticmethod
    def list_logs(db: Session, limit: int = 100, offset: int = 0) -> List[AuditLog]:
        return db.query(AuditLog).order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()
