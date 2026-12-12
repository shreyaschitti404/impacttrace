
from src.ml.text_similarity import IncidentTextSimilarity
from src.ml.anomaly_detector import detect_cluster_anomalies


def test_tfidf_model_fits_messages():
    messages = [
        "payment gateway failed to establish database connectivity",
        "database connection could not be opened by payment gateway",
        "frontend image resizing returned invalid dimensions"
    ]

    model = IncidentTextSimilarity(threshold=0.25)
    model.fit(messages)

    assert model.enabled is True
    assert model.fit_message_count == 3


def test_tfidf_similarity_detects_related_messages():
    messages = [
        "payment gateway failed to establish database connectivity",
        "database connection could not be opened by payment gateway",
        "frontend image resizing returned invalid dimensions"
    ]

    model = IncidentTextSimilarity(threshold=0.25)
    model.fit(messages)

    similarity = model.similarity(
        messages[0],
        messages[1]
    )

    assert similarity > 0.25
    assert model.is_similar(messages[0], messages[1])


def test_tfidf_model_handles_insufficient_messages():
    model = IncidentTextSimilarity()
    model.fit(["database connection failed"])

    assert model.enabled is False

    assert model.is_similar(
        "database connection failed",
        "database connection failed"
    ) is False


def test_isolation_forest_handles_small_dataset():
    summaries = [
        {
            "error_count": 2,
            "affected_services": 1,
            "duration_seconds": 5
        },
        {
            "error_count": 3,
            "affected_services": 1,
            "duration_seconds": 8
        }
    ]

    result = detect_cluster_anomalies(summaries)

    assert result["enabled"] is False
    assert result["status"] == "insufficient_data"
    assert len(result["results"]) == 2


def test_isolation_forest_trains_with_enough_clusters():
    summaries = [
        {"error_count": 2, "affected_services": 1, "duration_seconds": 5},
        {"error_count": 3, "affected_services": 1, "duration_seconds": 8},
        {"error_count": 2, "affected_services": 2, "duration_seconds": 7},
        {"error_count": 4, "affected_services": 2, "duration_seconds": 9},
        {"error_count": 3, "affected_services": 1, "duration_seconds": 6},
        {"error_count": 200, "affected_services": 8, "duration_seconds": 3600}
    ]

    result = detect_cluster_anomalies(summaries)

    assert result["enabled"] is True
    assert result["status"] == "trained"
    assert len(result["results"]) == 6

    for item in result["results"]:
        assert item["available"] is True
        assert item["label"] in ("Typical", "Unusual")
        assert 0 <= item["relative_anomaly_score"] <= 100


def test_isolation_forest_handles_no_variation():
    summaries = [
        {"error_count": 3, "affected_services": 1, "duration_seconds": 5}
        for _ in range(6)
    ]

    result = detect_cluster_anomalies(summaries)

    assert result["enabled"] is False
    assert result["status"] == "insufficient_variation"
