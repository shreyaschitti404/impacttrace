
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
    get_affected_services,
    load_dependency_edges
)

from src.ml.text_similarity import IncidentTextSimilarity
from src.ml.anomaly_detector import detect_cluster_anomalies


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

    if hasattr(incidents, "columns"):
        if "service" not in incidents.columns:
            return []

        service_counts.update(
            incidents["service"].dropna().astype(str).tolist()
        )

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
            "explanation": (
                "No root cause candidate could be identified."
            )
        }

    root_service = candidate.get("service")

    explanation = (
        f"{root_service} is the earliest observed service "
        "in this correlated incident cluster. It is a candidate "
        "event source, not a confirmed cause."
    )

    if ranked_candidates:
        top_candidate = ranked_candidates[0]

        if top_candidate["service"] == root_service:
            explanation += (
                " It also ranks first under the weighted root cause "
                "scoring model."
            )
        else:
            explanation += (
                f" The weighted scoring model ranks "
                f"{top_candidate['service']} first, so the earliest "
                "event and highest-ranked candidate differ."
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
            "Incidents were grouped using a cluster-anchored "
            "time window, with service dependency and message "
            "similarity checks for extended correlations."
        ),
        "incident_messages": incident_messages,
        "timestamps": [
            timestamp.isoformat()
            if hasattr(timestamp, "isoformat")
            else str(timestamp)
            for timestamp in timestamps
        ]
    }


def run_analysis(
    file_path,
    window_seconds=10,
    dependency_file=None
):
    # 1. Load and validate incident data.
    incidents = process_incidents(file_path)

    # 2. Load explicitly configured service dependencies.
    configured_edges = load_dependency_edges(
        dependency_file
    )

    # 3. Build the service dependency graph.
    graph = build_service_graph(
        edges=configured_edges,
        incidents=incidents
    )

    # 4. Filter error incidents.
    errors = get_error_incidents(incidents)

    # 5. Fit TF-IDF on the uploaded error messages.
    text_similarity_model = IncidentTextSimilarity()

    if not errors.empty:
        text_similarity_model.fit(
            errors["message"].tolist()
        )

    # 6. Correlate using existing rules and TF-IDF.
    clusters = correlate_errors(
        errors,
        window_seconds=window_seconds,
        graph=graph,
        message_similarity_model=text_similarity_model
    )

    # 7. Summarize incident clusters.
    summaries = analyze_clusters(clusters)

    # 8. Detect unusual clusters.
    anomaly_analysis = detect_cluster_anomalies(
        summaries
    )

    all_dependency_edges = [
        {
            "source": source,
            "target": target
        }
        for source, target in graph.edges()
    ]

    incident_reports = []

    for index, (cluster, summary) in enumerate(
        zip(clusters, summaries)
    ):

        # Existing rule-based root cause logic.
        candidate = identify_candidate_root_event(cluster)

        ranked_candidates = rank_root_cause_candidates(
            cluster,
            graph,
            top_n=3
        )

        root_service = (
            candidate["service"]
            if candidate is not None
            else None
        )

        # Find downstream services using configured dependencies.
        affected_services = (
            get_affected_services(graph, root_service)
            if root_service is not None
            else []
        )

        visible_services = set(summary["services"])
        visible_services.update(affected_services)

        if root_service:
            visible_services.add(root_service)

        report_dependency_edges = [
            edge
            for edge in all_dependency_edges
            if (
                edge["source"] in visible_services
                and edge["target"] in visible_services
            )
        ]

        # Existing rule-based severity logic.
        severity_result = classify_incident_severity({
            "error_count": summary["error_count"],
            "affected_services_count": summary["affected_services"],
            "duration_seconds": summary["duration_seconds"],
            "services": summary["services"]
        })

        root_cause_explanation = build_root_cause_explanation(
            candidate,
            ranked_candidates
        )

        correlation_evidence = build_correlation_evidence(
            cluster,
            summary
        )

        # ML anomaly output corresponding to this cluster.
        anomaly_result = anomaly_analysis["results"][index]

        report = {
            "error_count": summary["error_count"],
            "affected_services_count": summary["affected_services"],
            "services": summary["services"],

            "start_time": summary["start_time"].isoformat(),
            "end_time": summary["end_time"].isoformat(),
            "duration_seconds": summary["duration_seconds"],

            "candidate_root_service": root_service,

            "candidate_root_message": (
                candidate["message"]
                if candidate is not None
                else None
            ),

            "potential_downstream_impact": affected_services,

            "dependency_edges": report_dependency_edges,

            "dependency_analysis_available": (
                len(configured_edges) > 0
            ),

            "root_cause_candidates": ranked_candidates,

            "root_cause_explanation": root_cause_explanation,

            "correlation_evidence": correlation_evidence,

            "severity": severity_result["severity"],
            "severity_score": severity_result["severity_score"],
            "severity_reasons": severity_result["severity_reasons"],
            "severity_metrics": severity_result["severity_metrics"],

            # Additional ML information.
            "ml_anomaly": anomaly_result
        }

        incident_reports.append(report)

    severity_distribution = get_severity_distribution(
        incident_reports
    )

    most_impacted_services = get_most_impacted_services(
        incidents
    )

    overall_severity = "Low"

    for report in incident_reports:
        severity = report.get("severity", "Low")

        if SEVERITY_ORDER.get(
            severity, 0
        ) > SEVERITY_ORDER.get(overall_severity, 0):
            overall_severity = severity

    total_services = incidents["service"].nunique()

    return {
        "total_incidents": len(incidents),
        "total_errors": len(errors),
        "total_clusters": len(clusters),

        "incident_reports": incident_reports,

        "overall_severity": overall_severity,
        "severity_distribution": severity_distribution,

        "most_impacted_services": most_impacted_services,

        "dependency_configuration": {
            "configured_edges": len(configured_edges),
            "analysis_available": len(configured_edges) > 0,
            "message": (
                "Explicit service dependencies are configured."
                if configured_edges
                else
                "No service dependencies configured. "
                "Downstream impact cannot be established."
            )
        },

        "analysis_metadata": {
            "correlation_window_seconds": window_seconds,
            "total_services": int(total_services),
            "analysis_timestamp": datetime.now().astimezone().isoformat(),

            "ml_models": {
                "message_similarity": {
                    "algorithm": "TF-IDF with cosine similarity",
                    "enabled": text_similarity_model.enabled,
                    "similarity_threshold": (
                        text_similarity_model.threshold
                    ),
                    "training_messages": (
                        text_similarity_model.fit_message_count
                    )
                },

                "cluster_anomaly_detection": {
                    "algorithm": "IsolationForest",
                    "enabled": anomaly_analysis["enabled"],
                    "status": anomaly_analysis["status"],
                    "minimum_clusters_required": (
                        anomaly_analysis["minimum_clusters_required"]
                    )
                }
            }
        }
    }
