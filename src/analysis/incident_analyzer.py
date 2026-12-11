
from src.processing.incident_processor import (
    process_incidents,
    get_error_incidents,
    correlate_errors,
    analyze_clusters
)

from src.analysis.root_cause_analysis import (
    identify_candidate_root_event,
    rank_root_cause_candidates
)

from src.analysis.severity_classifier import (
    classify_incident_severity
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

    # Export actual dependency edges
    dependency_edges = [
        {
            "source": source,
            "target": target
        }
        for source, target in graph.edges()
    ]

    incident_reports = []

    # Analyze each cluster
    for cluster, summary in zip(clusters, summaries):

        # Existing earliest-event candidate
        candidate = identify_candidate_root_event(cluster)

        # Ranked root cause candidates
        ranked_candidates = rank_root_cause_candidates(
            cluster,
            graph,
            top_n=3
        )

        # Determine potentially affected services
        affected_services = (
            get_affected_services(
                graph,
                candidate["service"]
            )
            if candidate is not None
            else []
        )

        # Classify incident severity
        severity_result = classify_incident_severity({
            "error_count": summary["error_count"],
            "affected_services_count": summary["affected_services"],
            "duration_seconds": summary["duration_seconds"],
            "services": summary["services"]
        })

        # Build incident report
        report = {
            "error_count": summary["error_count"],
            "affected_services_count": summary["affected_services"],
            "services": summary["services"],
            "start_time": summary["start_time"].isoformat(),
            "end_time": summary["end_time"].isoformat(),
            "duration_seconds": summary["duration_seconds"],

            "candidate_root_service": (
                candidate["service"]
                if candidate is not None
                else None
            ),

            "candidate_root_message": (
                candidate["message"]
                if candidate is not None
                else None
            ),

            "potential_downstream_impact": affected_services,

            "dependency_edges": dependency_edges,

            # Ranked root cause candidates
            "root_cause_candidates": ranked_candidates,

            # Incident severity classification
            "severity": severity_result["severity"],
            "severity_reasons": severity_result["severity_reasons"]
        }

        incident_reports.append(report)

    return {
        "total_incidents": len(incidents),
        "total_errors": len(errors),
        "total_clusters": len(clusters),
        "incident_reports": incident_reports
    }
