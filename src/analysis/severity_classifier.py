
def classify_incident_severity(report):
    """
    Assign a rule-based severity level to an incident cluster.

    Rules use error count, affected service count, and cluster duration.
    This is a heuristic classification, not a formal SLA assessment.
    """

    error_count = report.get("error_count", 0)
    affected_services = report.get(
        "affected_services_count",
        len(report.get("services", []))
    )
    duration_seconds = report.get("duration_seconds", 0)

    reasons = []

    # Critical: widespread and sustained incident
    if (
        error_count >= 10
        and affected_services >= 3
        and duration_seconds >= 60
    ):
        severity = "Critical"
        reasons.append("High error volume across multiple services")
        reasons.append("Incident persisted for at least 60 seconds")

    # High: substantial errors or multi-service impact
    elif error_count >= 8 or affected_services >= 3:
        severity = "High"

        if error_count >= 8:
            reasons.append("High number of error events")

        if affected_services >= 3:
            reasons.append("Three or more affected services")

    # Medium: moderate number of errors or multiple services
    elif error_count >= 4 or affected_services >= 2:
        severity = "Medium"

        if error_count >= 4:
            reasons.append("Moderate error volume")

        if affected_services >= 2:
            reasons.append("More than one affected service")

    # Low: small, localized cluster
    else:
        severity = "Low"
        reasons.append("Small error cluster with limited service impact")

    return {
        "severity": severity,
        "severity_reasons": reasons
    }
