
import networkx as nx


TEMPORAL_WEIGHT = 0.45
DEPENDENCY_WEIGHT = 0.35
FREQUENCY_WEIGHT = 0.20


def identify_candidate_root_event(cluster):
    if not cluster:
        return None

    valid_incidents = [
        incident
        for incident in cluster
        if incident.get("timestamp") is not None
    ]

    if not valid_incidents:
        return None

    return min(
        valid_incidents,
        key=lambda incident: incident["timestamp"]
    )


def calculate_temporal_score(first_timestamp, earliest_time, time_range):
    if time_range <= 0:
        return 1.0

    elapsed = (
        first_timestamp - earliest_time
    ).total_seconds()

    return max(
        0.0,
        min(1.0, 1.0 - elapsed / time_range)
    )


def calculate_dependency_score(service, graph, max_downstream):
    if service not in graph or max_downstream <= 0:
        return 0.0, 0

    downstream_count = len(
        nx.descendants(graph, service)
    )

    dependency_score = (
        downstream_count / max_downstream
    )

    return min(1.0, dependency_score), downstream_count


def calculate_frequency_score(event_count, max_event_count):
    if max_event_count <= 0:
        return 0.0

    return min(
        1.0,
        event_count / max_event_count
    )


def rank_root_cause_candidates(cluster, graph, top_n=3):
    if not cluster or top_n <= 0:
        return []

    valid_incidents = [
        incident
        for incident in cluster
        if incident.get("service")
        and incident.get("timestamp") is not None
    ]

    if not valid_incidents:
        return []

    timestamps = [
        incident["timestamp"]
        for incident in valid_incidents
    ]

    earliest_time = min(timestamps)
    latest_time = max(timestamps)

    time_range = (
        latest_time - earliest_time
    ).total_seconds()

    max_downstream = max(
        (
            len(nx.descendants(graph, service))
            for service in graph.nodes
        ),
        default=0
    )

    service_counts = {}

    for incident in valid_incidents:
        service = incident["service"]

        if service not in service_counts:
            service_counts[service] = {
                "count": 0,
                "messages": [],
                "timestamps": []
            }

        service_counts[service]["count"] += 1

        if incident.get("message"):
            service_counts[service]["messages"].append(
                incident["message"]
            )

        service_counts[service]["timestamps"].append(
            incident["timestamp"]
        )

    max_event_count = max(
        data["count"]
        for data in service_counts.values()
    )

    candidates = []

    for service, data in service_counts.items():

        first_timestamp = min(data["timestamps"])

        # Temporal score
        temporal_score = calculate_temporal_score(
            first_timestamp,
            earliest_time,
            time_range
        )

        # Dependency score
        dependency_score, downstream_count = (
            calculate_dependency_score(
                service,
                graph,
                max_downstream
            )
        )

        # Frequency score
        frequency_score = calculate_frequency_score(
            data["count"],
            max_event_count
        )

        # Combined candidate score
        score = (
            TEMPORAL_WEIGHT * temporal_score
            + DEPENDENCY_WEIGHT * dependency_score
            + FREQUENCY_WEIGHT * frequency_score
        )

        reasons = []

        if temporal_score >= 0.8:
            reasons.append(
                "Service reported errors near the beginning "
                "of the incident cluster"
            )

        elif temporal_score >= 0.5:
            reasons.append(
                "Service reported errors relatively early "
                "in the incident cluster"
            )

        if downstream_count > 0:
            reasons.append(
                f"Service has {downstream_count} downstream "
                "dependent service(s)"
            )

        if frequency_score >= 0.8:
            reasons.append(
                "Service has a high relative error frequency "
                "within this cluster"
            )

        reasons.append(
            f"{data['count']} error event(s) were reported "
            "by this service"
        )

        candidates.append({
            "service": service,
            "message": (
                data["messages"][0]
                if data["messages"]
                else "No incident message available"
            ),
            "timestamp": first_timestamp.isoformat(),
            "event_count": data["count"],

            "temporal_score": round(
                temporal_score, 3
            ),

            "dependency_score": round(
                dependency_score, 3
            ),

            "frequency_score": round(
                frequency_score, 3
            ),

            "candidate_score": round(
                score, 3
            ),

            "score_explanation": {
                "temporal_weight": TEMPORAL_WEIGHT,
                "dependency_weight": DEPENDENCY_WEIGHT,
                "frequency_weight": FREQUENCY_WEIGHT,

                "temporal_contribution": round(
                    TEMPORAL_WEIGHT * temporal_score, 3
                ),

                "dependency_contribution": round(
                    DEPENDENCY_WEIGHT * dependency_score, 3
                ),

                "frequency_contribution": round(
                    FREQUENCY_WEIGHT * frequency_score, 3
                )
            },

            "downstream_service_count": downstream_count,
            "reasons": reasons
        })

    candidates.sort(
        key=lambda candidate: (
            candidate["candidate_score"],
            candidate["temporal_score"],
            candidate["dependency_score"]
        ),
        reverse=True
    )

    for rank, candidate in enumerate(
        candidates,
        start=1
    ):
        candidate["rank"] = rank

    return candidates[:top_n]
