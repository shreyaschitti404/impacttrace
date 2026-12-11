
from src.processing.incident_processor import process_incidents, get_error_incidents
file_path = "data/raw/sample_incidents.csv"
incidents = process_incidents(file_path)
print(incidents)
print("\nTotal incidents:", len(incidents))
print("\nEvent types:\n", incidents["incidenttype"].value_counts())
errors = get_error_incidents(incidents)
print("\nError incidents:")
print(errors)
print("\nTotal errors:", len(errors))
