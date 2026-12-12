
import "./MLInsights.css";

export function MLOverview({ result }) {
  const models = result?.analysis_metadata?.ml_models;
  const reports = result?.incident_reports || [];

  if (!models) {
    return (
      <section className="ml-overview ml-overview-unavailable">
        <div className="ml-overview-heading">
          <div>
            <span className="ml-eyebrow">MACHINE LEARNING</span>
            <h3>ML insights unavailable</h3>
            <p>
              This saved report does not contain ML metadata.
              Upload the incident CSV again to generate an ML-enhanced report.
            </p>
          </div>
          <span className="ml-status-badge ml-status-muted">
            No ML data
          </span>
        </div>
      </section>
    );
  }

  const textModel = models.message_similarity || {};
  const anomalyModel = models.cluster_anomaly_detection || {};

  const availableAnomalies = reports.filter(
    (report) => report.ml_anomaly?.available
  );

  const unusualCount = availableAnomalies.filter(
    (report) => report.ml_anomaly?.is_anomaly === true
  ).length;

  const textEnabled = textModel.enabled === true;
  const anomalyEnabled = anomalyModel.enabled === true;

  return (
    <section className="ml-overview">
      <div className="ml-overview-heading">
        <div>
          <span className="ml-eyebrow">INTELLIGENCE LAYER</span>
          <h3>Machine Learning Insights</h3>
          <p>
            ML-assisted incident correlation and anomaly detection
          </p>
        </div>

        <span
          className={`ml-status-badge ${
            textEnabled || anomalyEnabled
              ? "ml-status-active"
              : "ml-status-muted"
          }`}
        >
          {textEnabled || anomalyEnabled
            ? "ML engine active"
            : "Limited ML availability"}
        </span>
      </div>

      <div className="ml-model-grid">
        <div className="ml-model-card">
          <div className="ml-model-top">
            <span className="ml-model-icon ml-icon-blue">TF</span>
            <span
              className={`ml-model-state ${
                textEnabled ? "state-active" : "state-muted"
              }`}
            >
              {textEnabled ? "Enabled" : "Unavailable"}
            </span>
          </div>

          <h4>Message Similarity</h4>
          <p className="ml-model-description">
            TF-IDF and cosine similarity identify related incident messages.
          </p>

          <div className="ml-model-metrics">
            <div>
              <span>Messages processed</span>
              <strong>{textModel.training_messages ?? 0}</strong>
            </div>

            <div>
              <span>Similarity threshold</span>
              <strong>
                {typeof textModel.similarity_threshold === "number"
                  ? `${(textModel.similarity_threshold * 100).toFixed(0)}%`
                  : "N/A"}
              </strong>
            </div>
          </div>
        </div>

        <div className="ml-model-card">
          <div className="ml-model-top">
            <span className="ml-model-icon ml-icon-purple">IF</span>
            <span
              className={`ml-model-state ${
                anomalyEnabled ? "state-active" : "state-muted"
              }`}
            >
              {anomalyEnabled ? "Trained" : "Unavailable"}
            </span>
          </div>

          <h4>Cluster Anomaly Detection</h4>
          <p className="ml-model-description">
            Isolation Forest identifies clusters with unusual
            error volume, service breadth and duration.
          </p>

          <div className="ml-model-metrics">
            <div>
              <span>Clusters evaluated</span>
              <strong>{availableAnomalies.length} / {reports.length}</strong>
            </div>

            <div>
              <span>Unusual clusters</span>
              <strong>{unusualCount}</strong>
            </div>
          </div>

          {!anomalyEnabled && (
            <p className="ml-model-note">
              {anomalyModel.status === "insufficient_variation"
                ? "The dataset does not contain enough variation."
                : "More varied incident clusters are needed for training."}
            </p>
          )}
        </div>
      </div>

      <div className="ml-overview-footer">
        <span className="ml-footer-dot" />
        <span>
          Anomaly detection is relative to the clusters in this upload.
          It is not a probability or a replacement for incident severity.
        </span>
      </div>
    </section>
  );
}


export function MLAnomalyCard({ anomaly }) {
  if (!anomaly) {
    return (
      <div className="ml-anomaly-card ml-anomaly-unavailable">
        <div>
          <span className="ml-anomaly-eyebrow">ML ANOMALY ANALYSIS</span>
          <strong>ML result not available</strong>
          <p>This report does not contain anomaly detection results.</p>
        </div>
      </div>
    );
  }

  if (!anomaly.available) {
    return (
      <div className="ml-anomaly-card ml-anomaly-unavailable">
        <div>
          <span className="ml-anomaly-eyebrow">ML ANOMALY ANALYSIS</span>
          <strong>Analysis unavailable</strong>
          <p>
            {anomaly.explanation ||
              "Not enough varied clusters were available for anomaly detection."}
          </p>
        </div>
        <span className="ml-status-badge ml-status-muted">
          Insufficient data
        </span>
      </div>
    );
  }

  const isAnomaly = anomaly.is_anomaly === true;

  const score = Number(anomaly.relative_anomaly_score);

  const safeScore = Number.isFinite(score)
    ? Math.max(0, Math.min(100, score))
    : 0;

  return (
    <div
      className={`ml-anomaly-card ${
        isAnomaly ? "ml-anomaly-unusual" : "ml-anomaly-typical"
      }`}
    >
      <div className="ml-anomaly-content">
        <div className="ml-anomaly-heading">
          <div>
            <span className="ml-anomaly-eyebrow">
              ML ANOMALY ANALYSIS
            </span>
            <h4>
              {isAnomaly
                ? "Unusual incident pattern detected"
                : "No unusual pattern detected"}
            </h4>
          </div>

          <span
            className={`ml-status-badge ${
              isAnomaly ? "ml-status-warning" : "ml-status-active"
            }`}
          >
            {anomaly.label || (isAnomaly ? "Unusual" : "Typical")}
          </span>
        </div>

        <p className="ml-anomaly-explanation">
          {anomaly.explanation ||
            "The model compared this cluster with the other clusters in the upload."}
        </p>

        <div className="ml-score-header">
          <span>Relative anomaly rank</span>
          <strong>{safeScore.toFixed(0)} / 100</strong>
        </div>

        <div
          className="ml-score-track"
          role="progressbar"
          aria-label="Relative anomaly rank"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={safeScore}
        >
          <div
            className={`ml-score-fill ${
              isAnomaly ? "ml-score-warning" : "ml-score-normal"
            }`}
            style={{ width: `${safeScore}%` }}
          />
        </div>

        <span className="ml-score-disclaimer">
          Relative ranking only — not an anomaly probability or confidence score.
        </span>
      </div>
    </div>
  );
}
