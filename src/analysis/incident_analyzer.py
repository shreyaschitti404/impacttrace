
from src.processing.incident_processor import (
    process_incidents,
    get_error_incidents,
    correlate_errors,
    analyze_clusters
)
from src.analysis.root_cause_analysis import (
    identify_candidate_root_event
)
from src.dependency.service_graph import (
    build_service_graph,
    get_affected_services
)
def run_analysis(file_path, window_seconds=10):
    # Load and validate incidents
    incidents = process_incidents(file_path)

    # Filter errors
    errors = get_error_incidents(incidents)

    # Group errors by time proximity
    clusters = correlate_errors(errors, window_seconds)

    # Summarize clusters
    summaries = analyze_clusters(clusters)

    # Build service dependency graph
    graph = build_service_graph()

    incident_reports = []

    # Analyze each cluster
    for cluster, summary in zip(clusters, summaries):
        candidate = identify_candidate_root_event(cluster)

        affected_services = get_affected_services(
            graph,
            candidate["service"]
        ) if candidate is not None else []

        report = {
            "error_count": summary["error_count"],
            "affected_services_count": summary["affected_services"],
            "services": summary["services"],
            "start_time": summary["start_time"].isoformat(),
            "end_time": summary["end_time"].isoformat(),
            "duration_seconds": summary["duration_seconds"],
            "candidate_root_service": candidate["service"] if candidate is not None else None,
            "candidate_root_message": candidate["message"] if candidate is not None else None,
            "potential_downstream_impact": affected_services
        }

        incident_reports.append(report)

    return {
        "total_incidents": len(incidents),
        "total_errors": len(errors),
        "total_clusters": len(clusters),
        "incident_reports": incident_reports
    }
