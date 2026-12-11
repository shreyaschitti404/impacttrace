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
"""Gets error data from incident logs"""
#window seconds=10
def correlate_errors(errors, window_seconds=10):
    errors = errors.sort_values("timestamp").reset_index(drop=True)
    clusters = []
    current_cluster = []
    for _, incident in errors.iterrows():
        if not current_cluster:
            current_cluster.append(incident)
        else:
            time_difference = (
                incident["timestamp"] - current_cluster[-1]["timestamp"]
            ).total_seconds()

            if time_difference <= window_seconds:
                current_cluster.append(incident)
            else:
                clusters.append(current_cluster)
                current_cluster = [incident]
    if current_cluster:
        clusters.append(current_cluster)
    return clusters
"""Correlates error incidents based on a timeframe """
def analyze_clusters(clusters):
    summaries = []
    for cluster in clusters:
        timestamps = [incident["timestamp"] for incident in cluster]
        services = set(
            incident["service"] for incident in cluster
        )
        summary = {
            "error_count": len(cluster),
            "affected_services": len(services),
            "services": sorted(services),
            "start_time": min(timestamps),
            "end_time": max(timestamps),
            "duration_seconds": (
                max(timestamps) - min(timestamps)
            ).total_seconds()
        }
        summaries.append(summary)
    return summaries
"""Analyse and summarizes the error clusters"""