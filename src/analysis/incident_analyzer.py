
from collections import Counter
from datetime import datetime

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


SEVERITY_ORDER = {
    "Low": 1,
    "Medium": 2,
    "High": 3,
    "Critical": 4
}


def get_severity_distribution(reports):
    distribution = {
        "Critical": 0,
        "High": 0,
        "Medium": 0,
        "Low": 0
    }

    for report in reports:
        severity = report.get("severity", "Low")

        if severity in distribution:
            distribution[severity] += 1

    return distribution


def get_most_impacted_services(incidents):
    service_counts = Counter()

    if incidents is None:
        return []

    # Handle Pandas DataFrame
    if hasattr(incidents, "columns"):
        if "service" not in incidents.columns:
            return []

        service_counts.update(
            incidents["service"].dropna().astype(str).tolist()
        )

    # Handle list of dictionaries
    else:
        for incident in incidents:
            if isinstance(incident, dict):
                service = incident.get("service")
            else:
                service = getattr(incident, "service", None)

            if service:
                service_counts[str(service)] += 1

    return [
        {
            "service": service,
            "incident_count": count
        }
        for service, count in service_counts.most_common()
    ]


def build_root_cause_explanation(candidate, ranked_candidates):
    if candidate is None:
        return {
            "root_service": None,
            "explanation": "No root cause candidate could be identified."
        }

    root_service = candidate.get("service")

    explanation = (
        f"{root_service} is identified as the initial root cause candidate "
        f"because its incident occurred earliest in the correlated cluster."
    )

    if ranked_candidates:
        explanation += (
            " Additional root cause candidates have been ranked "
            "using the root cause analysis module."
        )

    return {
        "root_service": root_service,
        "explanation": explanation
    }


def build_correlation_evidence(cluster, summary):
    services = summary.get("services", [])

    incident_messages = [
        incident.get("message", "")
        for incident in cluster
        if incident.get("message")
    ]

    timestamps = [
        incident.get("timestamp")
        for incident in cluster
        if incident.get("timestamp") is not None
    ]

    return {
        "cluster_size": len(cluster),
        "services_involved": services,
        "shared_time_window": True,
        "temporal_correlation": (
            "Incidents were grouped using the configured time window."
        ),
        "incident_messages": incident_messages,
        "timestamps": [
            timestamp.isoformat()
            if hasattr(timestamp, "isoformat")
            else str(timestamp)
            for timestamp in timestamps
        ]
    }


def run_analysis(file_path, window_seconds=10):

    # Load and validate incidents
    incidents = process_incidents(file_path)

    # Filter errors
    errors = get_error_incidents(incidents)

    # Group errors by time proximity
    clusters = correlate_errors(
        errors,
        window_seconds
    )

    # Summarize clusters
    summaries = analyze_clusters(clusters)

    # Build service dependency graph
    graph = build_service_graph(incidents=incidents)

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

        # Identify earliest root event candidate
        candidate = identify_candidate_root_event(cluster)

        # Rank root cause candidates
        ranked_candidates = rank_root_cause_candidates(
            cluster,
            graph,
            top_n=3
        )

        # Determine potentially affected downstream services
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

        # Root cause explanation
        root_cause_explanation = build_root_cause_explanation(
            candidate,
            ranked_candidates
        )

        # Correlation evidence
        correlation_evidence = build_correlation_evidence(
            cluster,
            summary
        )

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

            "root_cause_candidates": ranked_candidates,

            "root_cause_explanation": root_cause_explanation,

            "correlation_evidence": correlation_evidence,

            "severity": severity_result["severity"],
            "severity_reasons": severity_result["severity_reasons"]
        }

        incident_reports.append(report)

    # Severity distribution across all clusters
    severity_distribution = get_severity_distribution(
        incident_reports
    )

    # Services with the highest incident frequency
    most_impacted_services = get_most_impacted_services(
        incidents
    )

    # Overall highest severity
    overall_severity = "Low"

    for report in incident_reports:
        severity = report.get("severity", "Low")

        if SEVERITY_ORDER.get(severity, 0) > SEVERITY_ORDER.get(
            overall_severity, 0
        ):
            overall_severity = severity

    # Total unique services from DataFrame
    total_services = (
        incidents["service"].nunique()
        if "service" in incidents.columns
        else 0
    )

    return {
        "total_incidents": len(incidents),
        "total_errors": len(errors),
        "total_clusters": len(clusters),

        "incident_reports": incident_reports,

        "overall_severity": overall_severity,
        "severity_distribution": severity_distribution,

        "most_impacted_services": most_impacted_services,

        "analysis_metadata": {
            "correlation_window_seconds": window_seconds,
            "total_services": int(total_services),
            "analysis_timestamp": datetime.now().isoformat()
        }
    }
