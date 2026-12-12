
import re

import networkx as nx
import pandas as pd


def load_incident(file_path):
    return pd.read_csv(file_path)


def validate_incidents(incidents):
    required_columns = [
        "timestamp",
        "service",
        "incidenttype",
        "message"
    ]

    if incidents is None or incidents.empty:
        raise ValueError("The incident dataset contains no records.")

    missing_columns = [
        column
        for column in required_columns
        if column not in incidents.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {', '.join(missing_columns)}"
        )

    incidents = incidents.copy()

    incidents["timestamp"] = pd.to_datetime(
        incidents["timestamp"],
        errors="coerce",
        utc=True
    )

    for column in ["service", "incidenttype", "message"]:
        incidents[column] = (
            incidents[column]
            .astype("string")
            .str.strip()
        )

    incidents["incidenttype"] = (
        incidents["incidenttype"].str.upper()
    )

    incidents = incidents.dropna(
        subset=[
            "timestamp",
            "service",
            "incidenttype",
            "message"
        ]
    )

    incidents = incidents[
        (incidents["service"] != "")
        & (incidents["incidenttype"] != "")
        & (incidents["message"] != "")
    ]

    incidents = incidents.sort_values(
        by="timestamp"
    ).reset_index(drop=True)

    if incidents.empty:
        raise ValueError(
            "No valid incident records remain after validation. "
            "Check timestamps, service names, incident types and messages."
        )

    return incidents


def process_incidents(file_path):
    incidents = load_incident(file_path)
    return validate_incidents(incidents)


def get_error_incidents(incidents):
    errors = incidents[
        incidents["incidenttype"] == "ERROR"
    ]

    return errors.copy()


def _message_tokens(message):
    tokens = re.findall(
        r"\b[a-z0-9_]+\b",
        str(message).lower()
    )

    return {
        token
        for token in tokens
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


def _related_to_cluster(
    incident,
    cluster,
    graph,
    message_similarity_threshold,
    message_similarity_model=None
):
    service = incident["service"]
    message = incident["message"]

    for existing in cluster:
        existing_service = existing["service"]
        existing_message = existing["message"]

        # Existing rule: same service.
        if service == existing_service:
            return True

        # Existing rule: connected services.
        if _services_related(
            graph,
            service,
            existing_service
        ):
            return True

        # Existing rule: token-based message similarity.
        if _messages_similar(
            message,
            existing_message,
            threshold=message_similarity_threshold
        ):
            return True

        # Additional ML signal: TF-IDF cosine similarity.
        if message_similarity_model is not None:
            if message_similarity_model.is_similar(
                message,
                existing_message
            ):
                return True

    return False


def correlate_errors(
    errors,
    window_seconds=10,
    graph=None,
    extended_window_multiplier=2,
    message_similarity_threshold=0.5,
    message_similarity_model=None
):
    if errors is None or errors.empty:
        return []

    errors = errors.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    window_seconds = max(0, float(window_seconds))

    extended_window_multiplier = max(
        1.0,
        float(extended_window_multiplier)
    )

    message_similarity_threshold = min(
        1.0,
        max(0.0, float(message_similarity_threshold))
    )

    clusters = []
    current_cluster = []

    for incident in errors.to_dict(orient="records"):

        if not current_cluster:
            current_cluster.append(incident)
            continue

        cluster_start = current_cluster[0]["timestamp"]

        elapsed_from_start = (
            incident["timestamp"] - cluster_start
        ).total_seconds()

        close_in_time = (
            elapsed_from_start <= window_seconds
        )

        related_event = _related_to_cluster(
            incident,
            current_cluster,
            graph,
            message_similarity_threshold,
            message_similarity_model
        )

        extended_related_event = (
            elapsed_from_start <= (
                window_seconds * extended_window_multiplier
            )
            and related_event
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
