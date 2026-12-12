
import numpy as np
from sklearn.ensemble import IsolationForest


MIN_CLUSTER_SAMPLES = 5


def _feature_matrix(cluster_summaries):
    rows = []

    for summary in cluster_summaries:
        error_count = max(
            0.0,
            float(summary.get("error_count", 0) or 0)
        )

        affected_services = max(
            0.0,
            float(summary.get("affected_services", 0) or 0)
        )

        duration = max(
            0.0,
            float(summary.get("duration_seconds", 0) or 0)
        )

        rows.append([
            np.log1p(error_count),
            np.log1p(affected_services),
            np.log1p(duration)
        ])

    return np.asarray(rows, dtype=float)


def detect_cluster_anomalies(
    cluster_summaries,
    min_samples=MIN_CLUSTER_SAMPLES
):
    """
    Detect unusual clusters relative to other clusters
    in the same uploaded dataset.

    The relative score is not a probability.
    """

    count = len(cluster_summaries)

    unavailable_result = {
        "available": False,
        "label": "Unavailable",
        "is_anomaly": None,
        "relative_anomaly_score": None,
        "explanation": (
            "Not enough varied incident clusters to train "
            "a meaningful anomaly detection model."
        )
    }

    if count < min_samples:
        return {
            "enabled": False,
            "status": "insufficient_data",
            "algorithm": "IsolationForest",
            "minimum_clusters_required": min_samples,
            "results": [
                unavailable_result.copy()
                for _ in cluster_summaries
            ]
        }

    features = _feature_matrix(cluster_summaries)

    if not np.isfinite(features).all():
        raise ValueError(
            "Cluster features contain invalid numeric values."
        )

    if np.unique(features, axis=0).shape[0] < 2:
        return {
            "enabled": False,
            "status": "insufficient_variation",
            "algorithm": "IsolationForest",
            "minimum_clusters_required": min_samples,
            "results": [
                unavailable_result.copy()
                for _ in cluster_summaries
            ]
        }

    model = IsolationForest(
        n_estimators=150,
        contamination="auto",
        random_state=42
    )

    predictions = model.fit_predict(features)

    # Lower decision_function values indicate more unusual
    # observations, so negate them for relative ranking.
    raw_scores = -model.decision_function(features)

    ranks = np.argsort(
        np.argsort(raw_scores, kind="mergesort"),
        kind="mergesort"
    )

    denominator = max(count - 1, 1)

    relative_scores = (
        ranks.astype(float) / denominator
    ) * 100

    results = []

    for index, prediction in enumerate(predictions):
        is_anomaly = bool(prediction == -1)

        results.append({
            "available": True,
            "label": "Unusual" if is_anomaly else "Typical",
            "is_anomaly": is_anomaly,
            "relative_anomaly_score": round(
                float(relative_scores[index]), 2
            ),
            "explanation": (
                "This cluster differs from other clusters in this "
                "upload based on error volume, service breadth "
                "and duration."
            )
        })

    return {
        "enabled": True,
        "status": "trained",
        "algorithm": "IsolationForest",
        "minimum_clusters_required": min_samples,
        "results": results
    }
