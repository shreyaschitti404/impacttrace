
def rank_root_cause_candidates(cluster, graph, top_n=3):
    if not cluster:
        return []

    candidates = []

    timestamps = [
        incident["timestamp"]
        for incident in cluster
    ]

    earliest_time = min(timestamps)
    latest_time = max(timestamps)

    time_range = (
        latest_time - earliest_time
    ).total_seconds()

    max_downstream = max(
        (
            len(__import__("networkx").descendants(graph, service))
            for service in graph.nodes
        ),
        default=0
    )

    for incident in cluster:
        service = incident["service"]
        timestamp = incident["timestamp"]

        # Earlier events receive a higher temporal score
        if time_range == 0:
            temporal_score = 1.0
        else:
            elapsed = (
                timestamp - earliest_time
            ).total_seconds()

            temporal_score = 1 - (
                elapsed / time_range
            )

        # Upstream services with more downstream dependencies
        # receive a higher dependency score
        if service in graph and max_downstream > 0:
            downstream_count = len(
                __import__("networkx").descendants(
                    graph,
                    service
                )
            )

            dependency_score = (
                downstream_count / max_downstream
            )
        else:
            dependency_score = 0.0

        # Weighted heuristic score
        score = (
            0.6 * temporal_score
            + 0.4 * dependency_score
        )

        reasons = []

        if temporal_score >= 0.8:
            reasons.append("Occurred early in the incident cluster")

        if dependency_score > 0:
            reasons.append("Has downstream service dependencies")

        candidates.append({
            "service": service,
            "message": incident["message"],
            "timestamp": timestamp.isoformat(),
            "temporal_score": round(temporal_score, 3),
            "dependency_score": round(dependency_score, 3),
            "candidate_score": round(score, 3),
            "reasons": reasons
        })

    # Rank candidates from highest to lowest score
    candidates.sort(
        key=lambda candidate: candidate["candidate_score"],
        reverse=True
    )

    for rank, candidate in enumerate(candidates, start=1):
        candidate["rank"] = rank

    return candidates[:top_n]


def identify_candidate_root_event(cluster):
    if not cluster:
        return None

    earliest_incident = min(
        cluster,
        key=lambda incident: incident["timestamp"]
    )

    return earliest_incident
