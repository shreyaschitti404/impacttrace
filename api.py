
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from src.analysis.incident_analyzer import run_analysis
from src.database import SessionLocal
from src.models import IncidentAnalysis

import tempfile
import shutil
import os
import pandas as pd
import traceback
from datetime import datetime


app = FastAPI(
    title="ImpactTrace API",
    description="Incident correlation, root cause analysis, severity intelligence and impact tracking platform",
    version="2.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


SEVERITY_ORDER = {
    "Low": 1,
    "Medium": 2,
    "High": 3,
    "Critical": 4
}


def get_report_severity(analysis_result):
    reports = analysis_result.get("incident_reports", [])

    highest_severity = "Low"

    for report in reports:
        severity = report.get("severity", "Low")

        if SEVERITY_ORDER.get(severity, 0) > SEVERITY_ORDER.get(
            highest_severity, 0
        ):
            highest_severity = severity

    return highest_severity


def get_severity_distribution(analysis_result):
    distribution = {
        "Critical": 0,
        "High": 0,
        "Medium": 0,
        "Low": 0
    }

    reports = analysis_result.get("incident_reports", [])

    for report in reports:
        severity = report.get("severity", "Low")

        if severity in distribution:
            distribution[severity] += 1

    return distribution


def get_analysis_summary(record):
    result = record.analysis_result or {}

    return {
        "id": record.id,
        "filename": record.filename,
        "total_incidents": record.total_incidents,
        "total_errors": record.total_errors,
        "total_clusters": record.total_clusters,
        "severity": get_report_severity(result),
        "severity_distribution": get_severity_distribution(result),
        "created_at": record.created_at.isoformat()
    }


def get_analysis_record(db, analysis_id):
    record = (
        db.query(IncidentAnalysis)
        .filter(IncidentAnalysis.id == analysis_id)
        .first()
    )

    if record is None:
        raise HTTPException(
            status_code=404,
            detail=f"Analysis report with ID {analysis_id} was not found."
        )

    return record


@app.get("/")
def home():
    return {
        "message": "ImpactTrace API is running",
        "status": "operational",
        "version": "2.0.0",
        "features": [
            "Incident correlation",
            "Root cause analysis",
            "Severity intelligence",
            "Service dependency analysis",
            "Historical analysis",
            "Analysis comparison"
        ]
    }


@app.post("/analyze")
def analyze_incidents(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a CSV file"
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".csv",
            delete=False
        ) as temp_file:
            temp_path = temp_file.name
            shutil.copyfileobj(file.file, temp_file)

        try:
            df = pd.read_csv(temp_path)

        except pd.errors.EmptyDataError:
            raise HTTPException(
                status_code=400,
                detail="The uploaded CSV is empty."
            )

        except pd.errors.ParserError:
            raise HTTPException(
                status_code=400,
                detail="The uploaded CSV format is invalid."
            )

        required_columns = [
            "timestamp",
            "service",
            "incidenttype",
            "message"
        ]

        missing_columns = [
            col for col in required_columns
            if col not in df.columns
        ]

        if missing_columns:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required columns: {', '.join(missing_columns)}"
            )

        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="The uploaded CSV contains no incident records."
            )
        if df[required_columns].isnull().any().any():
            raise HTTPException(
                status_code=400,
                detail="Required columns contain missing values."
            )

        df["service"] = df["service"].astype(str).str.strip()
        df["incidenttype"] = (
            df["incidenttype"]
            .astype(str)
            .str.strip()
            .str.upper()
        )
        df["message"] = df["message"].astype(str).str.strip()

        if (df["service"] == "").any():
            raise HTTPException(
                status_code=400,
                detail="Service names cannot be empty."
            )

        if (df["message"] == "").any():
            raise HTTPException(
                status_code=400,
                detail="Incident messages cannot be empty."
            )
        print("\n========== IMPACTTRACE ANALYSIS START ==========")

        try:
            result = run_analysis(temp_path)

        except ValueError as validation_error:
            raise HTTPException(
                status_code=400,
                detail=str(validation_error)
            )

        print("Analysis pipeline completed.")

        if not isinstance(result, dict):
            raise HTTPException(
                status_code=500,
                detail="Analysis engine returned an invalid result."
            )

        total_incidents = int(result.get("total_incidents", len(df)))
        total_errors = int(result.get("total_errors", 0))

        total_clusters = result.get("total_clusters", 0)

        db = SessionLocal()

        try:
            analysis_record = IncidentAnalysis(
                filename=file.filename,
                total_incidents=total_incidents,
                total_errors=total_errors,
                total_clusters=total_clusters,
                analysis_result=result,
                created_at=datetime.now()
            )

            db.add(analysis_record)
            db.commit()
            db.refresh(analysis_record)

            print(
                f"Analysis saved successfully. ID: {analysis_record.id}"
            )

        except Exception:
            db.rollback()

            print("\n========== DATABASE ERROR ==========")
            traceback.print_exc()

            raise HTTPException(
                status_code=500,
                detail="Database saving failed. Check backend traceback."
            )

        finally:
            db.close()

        print("========== IMPACTTRACE ANALYSIS END ==========\n")

        return result

    except HTTPException:
        raise

    except Exception as error:
        print("\n========== ANALYSIS FAILURE TRACEBACK ==========")
        traceback.print_exc()
        print("========== END TRACEBACK ==========\n")

        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(error)}"
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


@app.get("/history")
def get_analysis_history():
    db = SessionLocal()

    try:
        records = (
            db.query(IncidentAnalysis)
            .order_by(IncidentAnalysis.created_at.desc())
            .all()
        )

        history = [
            get_analysis_summary(record)
            for record in records
        ]

        return {
            "total_analyses": len(history),
            "history": history
        }

    except Exception:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve analysis history."
        )

    finally:
        db.close()


@app.get("/history/{analysis_id}")
def get_analysis_report(analysis_id: int):
    db = SessionLocal()

    try:
        record = get_analysis_record(db, analysis_id)

        report = get_analysis_summary(record)

        report["analysis_result"] = record.analysis_result

        return report

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve analysis report."
        )

    finally:
        db.close()


@app.get("/history/compare/{first_id}/{second_id}")
def compare_analysis_reports(first_id: int, second_id: int):
    db = SessionLocal()

    try:
        first_record = get_analysis_record(db, first_id)
        second_record = get_analysis_record(db, second_id)

        first_summary = get_analysis_summary(first_record)
        second_summary = get_analysis_summary(second_record)

        incident_difference = (
            second_record.total_incidents -
            first_record.total_incidents
        )

        error_difference = (
            second_record.total_errors -
            first_record.total_errors
        )

        cluster_difference = (
            second_record.total_clusters -
            first_record.total_clusters
        )

        severity_difference = {}

        first_distribution = first_summary["severity_distribution"]
        second_distribution = second_summary["severity_distribution"]

        for severity in SEVERITY_ORDER:
            severity_difference[severity] = (
                second_distribution[severity] -
                first_distribution[severity]
            )

        return {
            "comparison": {
                "older_analysis": first_summary,
                "newer_analysis": second_summary
            },
            "changes": {
                "total_incidents": incident_difference,
                "total_errors": error_difference,
                "total_clusters": cluster_difference,
                "severity_distribution": severity_difference
            },
            "interpretation": {
                "incident_change": (
                    "increased" if incident_difference > 0
                    else "decreased" if incident_difference < 0
                    else "unchanged"
                ),
                "error_change": (
                    "increased" if error_difference > 0
                    else "decreased" if error_difference < 0
                    else "unchanged"
                ),
                "cluster_change": (
                    "increased" if cluster_difference > 0
                    else "decreased" if cluster_difference < 0
                    else "unchanged"
                )
            }
        }

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Failed to compare analysis reports."
        )

    finally:
        db.close()
