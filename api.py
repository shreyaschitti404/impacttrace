
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from src.analysis.incident_analyzer import run_analysis
from src.database import SessionLocal
from src.models import IncidentAnalysis

import tempfile
import shutil
import os
import pandas as pd
from datetime import datetime


app = FastAPI(
    title="ImpactTrace API",
    description="Incident correlation and impact analysis platform",
    version="1.0.0"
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


@app.get("/")
def home():
    return {
        "message": "ImpactTrace API is running",
        "status": "operational"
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

        # Validate CSV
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

        # Run analysis
        result = run_analysis(temp_path)

        # Calculate summary counts
        total_incidents = len(df)

        total_errors = int(
            (
                df["incidenttype"]
                .astype(str)
                .str.upper() == "ERROR"
            ).sum()
        )

        total_clusters = result.get("total_clusters", 0)

        # Save analysis to PostgreSQL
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

        except Exception as error:
            db.rollback()

            raise HTTPException(
                status_code=500,
                detail=f"Database saving failed: {str(error)}"
            )

        finally:
            db.close()

        return result

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


# Retrieve previous analysis records
@app.get("/history")
def get_analysis_history():
    db = SessionLocal()

    try:
        records = (
            db.query(IncidentAnalysis)
            .order_by(IncidentAnalysis.created_at.desc())
            .all()
        )

        history = []

        for record in records:
            history.append({
                "id": record.id,
                "filename": record.filename,
                "total_incidents": record.total_incidents,
                "total_errors": record.total_errors,
                "total_clusters": record.total_clusters,
                "created_at": record.created_at.isoformat()
            })

        return {
            "total_analyses": len(history),
            "history": history
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve analysis history: {str(error)}"
        )

    finally:
        db.close()


# Retrieve a complete saved analysis by ID
@app.get("/history/{analysis_id}")
def get_analysis_report(analysis_id: int):
    db = SessionLocal()

    try:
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

        return {
            "id": record.id,
            "filename": record.filename,
            "total_incidents": record.total_incidents,
            "total_errors": record.total_errors,
            "total_clusters": record.total_clusters,
            "created_at": record.created_at.isoformat(),
            "analysis_result": record.analysis_result
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve analysis report: {str(error)}"
        )

    finally:
        db.close()
