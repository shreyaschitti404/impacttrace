
from src.analysis.incident_analyzer import run_analysis

file_path = "data/raw/sample_incidents.csv"

result = run_analysis(file_path)

print("\nIMPACTTRACE ANALYSIS REPORT")
print("=" * 35)

print("Total incidents:", result["total_incidents"])
print("Total errors:", result["total_errors"])
print("Total clusters:", result["total_clusters"])

for i, report in enumerate(result["incident_reports"], start=1):
    print(f"\nIncident Cluster {i}")
    print("-" * 25)

    for key, value in report.items():
        print(f"{key}: {value}")
