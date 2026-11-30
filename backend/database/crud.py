"""
Database CRUD Operations for Case History, Versioned Reports, and Doctor Feedback.
Maintains backward compatibility for legacy API routes and tests while mapping cleanly
to the Phase 4 10-table relational schema.
"""

import datetime
from sqlalchemy.orm import Session
from backend.database.models import Upload, Prediction, ClinicalReport, DoctorFeedback, User, Case


def create_upload_record(
    db: Session,
    patient_id: str,
    filename: str,
    format_str: str,
    species: str,
    modality: str,
    body_part: str,
    file_path: str = None
) -> Upload:
    # Check or create default case
    case = db.query(Case).filter(Case.patient_synthetic_id == patient_id).first()
    if not case:
        case = Case(
            patient_synthetic_id=patient_id,
            modality=modality,
            body_part=body_part,
            status="ACTIVE"
        )
        db.add(case)
        db.commit()
        db.refresh(case)

    upload = Upload(
        case_id=case.id,
        patient_id=patient_id,
        filename=filename,
        format=format_str,
        species=species,
        modality=modality,
        body_part=body_part,
        file_path=file_path
    )
    db.add(upload)
    db.commit()
    db.refresh(upload)
    return upload


def create_prediction_record(
    db: Session,
    upload_id: str,
    predicted_class: int,
    diagnosis_name: str,
    confidence: float,
    severity_grade: str,
    dominant_pathway: str,
    routing_weights: list,
    degradation_metrics: dict,
    kb_finding: dict
) -> Prediction:
    upload = db.query(Upload).filter(Upload.id == upload_id).first()
    case_id = upload.case_id if upload else None

    pred = Prediction(
        case_id=case_id,
        upload_id=upload_id,
        predicted_class=predicted_class,
        diagnosis_name=diagnosis_name,
        confidence=confidence,
        severity_grade=severity_grade,
        dominant_pathway=dominant_pathway,
        routing_weights_json=routing_weights,
        degradation_metrics_json=degradation_metrics,
        knowledge_base_json=kb_finding
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return pred


def create_initial_report_draft(
    db: Session,
    prediction_id: str,
    diagnosis_name: str,
    severity_grade: str
) -> ClinicalReport:
    """Creates the v1.0 AI Initial Draft Report"""
    pred = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    case_id = pred.case_id if pred else None

    report = ClinicalReport(
        case_id=case_id,
        prediction_id=prediction_id,
        version="1.0",
        status="draft",
        doctor_name="AI Autonomous Triage",
        doctor_notes="Autonomous baseline prediction generated via MedViTV2 Input-Adaptive Feature Routing.",
        final_diagnosis=diagnosis_name,
        final_severity=severity_grade
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def save_report_version(
    db: Session,
    prediction_id: str,
    doctor_name: str,
    doctor_license: str,
    doctor_notes: str,
    final_diagnosis: str,
    final_severity: str,
    status: str = "reviewed"
) -> ClinicalReport:
    """
    Creates a new versioned report entry (e.g. v1.1, v2.0).
    Computes next version number automatically.
    """
    pred = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    case_id = pred.case_id if pred else None

    existing_count = db.query(ClinicalReport).filter(ClinicalReport.prediction_id == prediction_id).count()
    if status == "approved":
        new_version = "2.0"
    else:
        new_version = f"1.{existing_count}"

    report = ClinicalReport(
        case_id=case_id,
        prediction_id=prediction_id,
        version=new_version,
        status=status,
        doctor_name=doctor_name,
        doctor_license=doctor_license,
        doctor_notes=doctor_notes,
        final_diagnosis=final_diagnosis,
        final_severity=final_severity,
        signed_at=datetime.datetime.now(datetime.timezone.utc) if status == "approved" else None
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def submit_doctor_feedback(
    db: Session,
    prediction_id: str,
    doctor_name: str,
    agrees_with_ai: bool,
    accuracy_rating: int,
    localization_rating: int,
    routing_rating: int,
    comments: str = "",
    corrected_diagnosis: str = ""
) -> DoctorFeedback:
    feedback = DoctorFeedback(
        prediction_id=prediction_id,
        doctor_name=doctor_name,
        agrees_with_ai=agrees_with_ai,
        diagnostic_accuracy_rating=accuracy_rating,
        localization_rating=localization_rating,
        routing_utility_rating=routing_rating,
        clinical_comments=comments,
        corrected_diagnosis=corrected_diagnosis
    )
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return feedback


def list_case_history(db: Session, species: str = None, limit: int = 50):
    query = db.query(Upload).order_by(Upload.created_at.desc())
    if species:
        query = query.filter(Upload.species == species)
    uploads = query.limit(limit).all()

    results = []
    for u in uploads:
        latest_pred = u.predictions[0] if u.predictions else None
        latest_report = latest_pred.reports[-1] if latest_pred and latest_pred.reports else None
        results.append({
            "upload_id": u.id,
            "patient_id": u.patient_id,
            "filename": u.filename,
            "format": u.format,
            "species": u.species,
            "modality": u.modality,
            "body_part": u.body_part,
            "created_at": u.created_at.strftime("%Y-%m-%d %H:%M"),
            "diagnosis": latest_report.final_diagnosis if latest_report else (latest_pred.diagnosis_name if latest_pred else "Pending"),
            "confidence": latest_pred.confidence if latest_pred else 0.0,
            "report_version": latest_report.version if latest_report else "None",
            "report_status": latest_report.status if latest_report else "unprocessed",
            "doctor_signed": latest_report.doctor_name if (latest_report and latest_report.status == "approved") else None
        })
    return results


def get_case_audit_trail(db: Session, upload_id: str):
    upload = db.query(Upload).filter(Upload.id == upload_id).first()
    if not upload:
        return None

    predictions_data = []
    for p in upload.predictions:
        reports_data = [
            {
                "id": r.id,
                "version": r.version,
                "status": r.status,
                "doctor_name": r.doctor_name,
                "doctor_license": r.doctor_license,
                "doctor_notes": r.doctor_notes,
                "final_diagnosis": r.final_diagnosis,
                "final_severity": r.final_severity,
                "signed_at": r.signed_at.strftime("%Y-%m-%d %H:%M:%S") if r.signed_at else None,
                "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S")
            }
            for r in p.reports
        ]

        feedback_data = [
            {
                "id": f.id,
                "doctor_name": f.doctor_name,
                "agrees_with_ai": f.agrees_with_ai,
                "accuracy_rating": f.diagnostic_accuracy_rating,
                "localization_rating": f.localization_rating,
                "routing_rating": f.routing_utility_rating,
                "comments": f.clinical_comments,
                "corrected_diagnosis": f.corrected_diagnosis,
                "created_at": f.created_at.strftime("%Y-%m-%d %H:%M:%S")
            }
            for f in p.feedback_entries
        ]

        predictions_data.append({
            "prediction_id": p.id,
            "ai_diagnosis": p.diagnosis_name,
            "confidence": p.confidence,
            "severity_grade": p.severity_grade,
            "dominant_pathway": p.dominant_pathway,
            "routing_weights": p.routing_weights_json,
            "degradation_metrics": p.degradation_metrics_json,
            "reports": reports_data,
            "feedback": feedback_data
        })

    return {
        "upload_id": upload.id,
        "patient_id": upload.patient_id,
        "filename": upload.filename,
        "format": upload.format,
        "species": upload.species,
        "modality": upload.modality,
        "body_part": upload.body_part,
        "created_at": upload.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "predictions": predictions_data
    }
