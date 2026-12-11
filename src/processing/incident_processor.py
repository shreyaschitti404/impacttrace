import pandas as pd
def load_incident(file_path):
    incidents=pd.read_csv(file_path)
    return incidents
"""Umm first function of project!"""
"""Loading of incidents data"""
def validate_incidents(incidents):
    required_columns=["timestamp","service","incidenttype","message"]
    for column in required_columns:
        if column not in incidents.columns:
            raise ValueError(f"Missing required column: {column}")
    incidents["timestamp"]=pd.to_datetime(incidents["timestamp"],errors="coerce",utc=True)
    incidents=incidents.dropna(subset=["timestamp","service","incidenttype","message"])
    incidents=incidents.sort_values(by="timestamp").reset_index(drop=True)
    return incidents
"""Validate the dataset"""
def process_incidents(file_path):
    incidents=load_incident(file_path)
    incidents=validate_incidents(incidents)
    return incidents
"""Loads,validates and processes the incident logs"""
def get_error_incidents(incidents):
    errors=incidents[incidents["incidenttype"]=="ERROR"]
    return errors
