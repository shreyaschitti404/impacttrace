
SEVERITY_THRESHOLDS = {
    "critical": {
        "error_count": 10,
        "affected_services": 3,
        "duration_seconds": 60
    },
    "high": {
        "error_count": 8,
        "affected_services": 3
    },
    "medium": {
        "error_count": 4,
        "affected_services": 2
    }
}


def calculate_severity_score(
    error_count,
    affected_services,
    duration_seconds
):
    error_score = min(error_count / 10, 1.0) * 40

    service_score = min(
        affected_services / 5,
        1.0
    ) * 35

    duration_score = min(
        duration_seconds / 120,
        1.0
    ) * 25

    return round(
        error_score + service_score + duration_score,
        2
    )


def classify_incident_severity(report):
    """
    Assign rule-based severity to an incident cluster.

    Considers error volume, affected services, duration,
    and an overall severity score.

    This is a heuristic classification and not a formal
    SLA or business-impact assessment.
    """

    error_count = report.get(
        "error_count",
        0
    )

    affected_services = report.get(
        "affected_services_count",
        len(report.get("services", []))
    )

    duration_seconds = report.get(
        "duration_seconds",
        0
    )

    reasons = []

    severity_score = calculate_severity_score(
        error_count,
        affected_services,
        duration_seconds
    )

    # Critical: widespread and sustained incident
    if (
        error_count >= SEVERITY_THRESHOLDS["critical"]["error_count"]
        and affected_services >= SEVERITY_THRESHOLDS["critical"]["affected_services"]
        and duration_seconds >= SEVERITY_THRESHOLDS["critical"]["duration_seconds"]
    ):
        severity = "Critical"

        reasons.append(
            "High error volume across multiple services"
        )

        reasons.append(
            "Incident persisted for at least 60 seconds"
        )

    # High: substantial errors or broad service impact
    elif (
        error_count >= SEVERITY_THRESHOLDS["high"]["error_count"]
        or affected_services >= SEVERITY_THRESHOLDS["high"]["affected_services"]
    ):
        severity = "High"

        if error_count >= 8:
            reasons.append(
                "High number of error events"
            )

        if affected_services >= 3:
            reasons.append(
                "Three or more affected services"
            )

    # Medium: moderate errors or multiple services
    elif (
        error_count >= SEVERITY_THRESHOLDS["medium"]["error_count"]
        or affected_services >= SEVERITY_THRESHOLDS["medium"]["affected_services"]
    ):
        severity = "Medium"

        if error_count >= 4:
            reasons.append(
                "Moderate error volume"
            )

        if affected_services >= 2:
            reasons.append(
                "More than one affected service"
            )

    # Low: small, localized cluster
    else:
        severity = "Low"

        reasons.append(
            "Small error cluster with limited service impact"
        )

    reasons.append(
        f"Severity score: {severity_score}/100"
    )

    return {
        "severity": severity,
        "severity_score": severity_score,
        "severity_reasons": reasons,
        "severity_metrics": {
            "error_count": error_count,
            "affected_services": affected_services,
            "duration_seconds": duration_seconds
        }
    }
