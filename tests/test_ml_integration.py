
from datetime import datetime, timedelta, timezone

import pandas as pd

from src.ml.text_similarity import IncidentTextSimilarity
from src.processing.incident_processor import correlate_errors


def test_tfidf_extends_incident_correlation():
    message_a = (
        "payment gateway failed to establish database connectivity"
    )

    message_b = (
        "database connection could not be opened by payment gateway"
    )

    messages = [message_a, message_b]

    model = IncidentTextSimilarity(threshold=0.25)
    model.fit(messages)

    assert model.enabled is True

    start = datetime.now(timezone.utc)

    errors = pd.DataFrame([
        {
            "timestamp": start,
            "service": "payment-service",
            "incidenttype": "ERROR",
            "message": message_a
        },
        {
            "timestamp": start + timedelta(seconds=15),
            "service": "order-service",
            "incidenttype": "ERROR",
            "message": message_b
        }
    ])

    # Without ML, these messages should remain separate
    # because they are outside the normal time window
    # and do not pass the existing token-similarity rule.
    normal_clusters = correlate_errors(
        errors,
        window_seconds=10
    )

    # With TF-IDF, the messages can be grouped if their
    # cosine similarity passes the configured threshold.
    ml_clusters = correlate_errors(
        errors,
        window_seconds=10,
        message_similarity_model=model
    )

    assert len(normal_clusters) == 2
    assert len(ml_clusters) == 1
    assert len(ml_clusters[0]) == 2
