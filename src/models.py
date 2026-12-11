from sqlalchemy import Column, Integer, String, DateTime, JSON
from src.database import Base


class IncidentAnalysis(Base):
    __tablename__ = "incident_analyses"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    total_incidents = Column(Integer, nullable=False)
    total_errors = Column(Integer, nullable=False)
    total_clusters = Column(Integer, nullable=False)
    analysis_result = Column(JSON, nullable=False)
    created_at = Column(DateTime, nullable=False)
