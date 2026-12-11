
import pandas as pd
import networkx as nx


def load_incident(file_path):
    return pd.read_csv(file_path)


def validate_incidents(incidents):
    required_columns = [
        "timestamp",
        "service",
        "incidenttype",
        "message"
    ]

    for column in required_columns:
        if column not in incidents.columns:
            raise ValueError(
                f"Missing required column: {column}"
            )

    incidents["timestamp"] = pd.to_datetime(
        incidents["timestamp"],
        errors="coerce",
        utc=True
    )

    incidents["service"] = (
        incidents["service"].astype(str).str.strip()
    )

    incidents["incidenttype"] = (
        incidents["incidenttype"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    incidents["message"] = (
        incidents["message"].astype(str).str.strip()
    )

    incidents = incidents.dropna(
        subset=["timestamp", "service", "incidenttype", "message"]
    )

    incidents = incidents[
        (incidents["service"] != "")
        & (incidents["message"] != "")
    ]

    incidents = incidents.sort_values(
        by="timestamp"
    ).reset_index(drop=True)

    return incidents


def process_incidents(file_path):
    incidents = load_incident(file_path)
    incidents = validate_incidents(incidents)

    return incidents


def get_error_incidents(incidents):
    errors = incidents[
        incidents["incidenttype"] == "ERROR"
    ]

    return errors.copy()


def _message_tokens(message):
    return {
        token.lower().strip(".,:;!?()[]{}")
        for token in str(message).split()
        if len(token) > 2
    }


def _messages_similar(message_a, message_b, threshold=0.5):
    tokens_a = _message_tokens(message_a)
    tokens_b = _message_tokens(message_b)

    if not tokens_a or not tokens_b:
        return False

    overlap = tokens_a.intersection(tokens_b)

    similarity = len(overlap) / len(
        tokens_a.union(tokens_b)
    )

    return similarity >= threshold


def _services_related(graph, service_a, service_b):
    if graph is None:
        return False

    if service_a not in graph or service_b not in graph:
        return False

    return (
        nx.has_path(graph, service_a, service_b)
        or nx.has_path(graph, service_b, service_a)
    )


def correlate_errors(
    errors,
    window_seconds=10,
    graph=None,
    extended_window_multiplier=2,
    message_similarity_threshold=0.5
):
    errors = errors.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    clusters = []
    current_cluster = []

    for _, incident in errors.iterrows():
        if not current_cluster:
            current_cluster.append(incident)
            continue

        previous = current_cluster[-1]

        time_difference = (
            incident["timestamp"] - previous["timestamp"]
        ).total_seconds()

        same_service = (
            incident["service"] == previous["service"]
        )

        related_services = _services_related(
            graph,
            incident["service"],
            previous["service"]
        )

        similar_message = _messages_similar(
            incident["message"],
            previous["message"],
            threshold=message_similarity_threshold
        )

        close_in_time = time_difference <= window_seconds

        extended_related_event = (
            time_difference <= (
                window_seconds * extended_window_multiplier
            )
            and (
                same_service
                or related_services
                or similar_message
            )
        )

        if close_in_time or extended_related_event:
            current_cluster.append(incident)
        else:
            clusters.append(current_cluster)
            current_cluster = [incident]

    if current_cluster:
        clusters.append(current_cluster)

    return clusters


def analyze_clusters(clusters):
    summaries = []

    for cluster in clusters:
        timestamps = [
            incident["timestamp"]
            for incident in cluster
        ]

        services = set(
            incident["service"]
            for incident in cluster
        )

        summary = {
            "error_count": len(cluster),
            "affected_services": len(services),
            "services": sorted(services),
            "start_time": min(timestamps),
            "end_time": max(timestamps),
            "duration_seconds": (
                max(timestamps) - min(timestamps)
            ).total_seconds()
        }

        summaries.append(summary)

    return summaries
