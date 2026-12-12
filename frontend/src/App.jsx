import ServiceGraph from "./ServiceGraph";
import { useEffect, useState } from "react";
import "./App.css";
import { MLOverview, MLAnomalyCard } from "./MLInsights";

function Icon({ name }) {
  const paths = {
    overview: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
    incidents: <><path d="M12 3 22 20H2L12 3Z" /><path d="M12 9v5" /><path d="M12 17h.01" /></>,
    graph: <><circle cx="6" cy="6" r="3" /><circle cx="18" cy="6" r="3" /><circle cx="12" cy="18" r="3" /><path d="M9 6h6M7.5 8.5l3 7M16.5 8.5l-3 7" /></>,
    analysis: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /><path d="M8 11h6M11 8v6" /></>,
    upload: <><path d="M12 16V4m-5 5 5-5 5 5" /><path d="M4 16v4h16v-4" /></>,
    settings: <><circle cx="12" cy="12" r="3" /><path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.6a8 8 0 0 1-1.8 1l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.8-1l-1.7.6-1.4-2.4 1.4-1.1a7 7 0 0 1 0-2l-1.4-1.1 1.4-2.4 1.7.6a8 8 0 0 1 1.8-1l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.8 1l1.7-.6 1.4 2.4-1.4 1.1a7 7 0 0 1 0 2Z" /></>,
    arrow: <><path d="M5 12h14" /><path d="m13 6 6 6-6 6" /></>,
    check: <><path d="m5 12 4 4L19 6" /></>,
    clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    server: <><rect x="3" y="4" width="18" height="7" rx="2" /><rect x="3" y="14" width="18" height="7" rx="2" /><path d="M7 7.5h.01M7 17.5h.01" /></>,
    alert: <><path d="M12 3 22 20H2L12 3Z" /><path d="M12 9v5M12 17h.01" /></>,
  };

  return (
    <svg
      className="icon"
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  );
}

function App() {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState("");

  const [selectedReport, setSelectedReport] = useState(null);
  const [reportLoading, setReportLoading] = useState(false);

  async function loadHistory() {
    setHistoryLoading(true);
    setHistoryError("");

    try {
      const response = await fetch("http://127.0.0.1:8000/history");
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to load analysis history.");
      }

      setHistory(data.history || []);
    } catch (err) {
      setHistoryError(err.message || "Unable to connect to the history API.");
    } finally {
      setHistoryLoading(false);
    }
  }

  async function loadReport(analysisId) {
    setReportLoading(true);
    setHistoryError("");

    try {
      const response = await fetch(
        `http://127.0.0.1:8000/history/${analysisId}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to load saved report.");
      }

      setSelectedReport(data);
      setResult(data.analysis_result);

      window.scrollTo({
        top: 0,
        behavior: "smooth",
      });
    } catch (err) {
      setHistoryError(err.message || "Unable to load saved report.");
    } finally {
      setReportLoading(false);
    }
  }

  function returnToOverview() {
    setSelectedReport(null);
    setResult(null);
    setFile(null);
    setError("");
  }

  useEffect(() => {
    loadHistory();
  }, []);

  async function analyzeIncidents() {
    if (!file) {
      setError("Select a CSV log file before starting analysis.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);
    setSelectedReport(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch("http://127.0.0.1:8000/analyze", {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Analysis failed");
      }

      setResult(data);
      await loadHistory();
    } catch (err) {
      setError(err.message || "Unable to connect to the analysis server.");
    } finally {
      setLoading(false);
    }
  }

  const reports = result?.incident_reports || [];

  const formatTime = (value) => {
    if (!value) return "Not available";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return value;

    return date.toLocaleString([], {
      dateStyle: "medium",
      timeStyle: "medium",
    });
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <Icon name="graph" />
          </div>
          <div>
            <h1>ImpactTrace</h1>
            <span>Incident Intelligence</span>
          </div>
        </div>

        <div className="sidebar-label">WORKSPACE</div>

        <nav className="sidebar-nav">
          <a className="nav-item active" href="#overview">
            <Icon name="overview" />
            <span>Overview</span>
          </a>

          <a className="nav-item" href="#incidents">
            <Icon name="incidents" />
            <span>Incidents</span>
          </a>

          <a className="nav-item" href="#impact">
            <Icon name="graph" />
            <span>Impact Analysis</span>
          </a>

          <a className="nav-item" href="#root-cause">
            <Icon name="analysis" />
            <span>Root Cause Analysis</span>
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-label">ANALYSIS ENGINE</div>

          <div className="engine-status">
            <span className="status-dot" />
            <div>
              <strong>Local analysis engine</strong>
              <span>FastAPI · CSV processing</span>
            </div>
          </div>

          <div className="sidebar-footer">
            ImpactTrace <span>·</span> MVP
          </div>
        </div>
      </aside>

      <main className="main-content" id="overview">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <Icon name="arrow" />
            <strong>
              {selectedReport ? "Saved Investigation" : "Incident Overview"}
            </strong>
          </div>

          <div className="topbar-right">
            <span className="environment-badge">
              <span className="status-dot" />
              Local Environment
            </span>
            <div className="avatar">IT</div>
          </div>
        </header>

        <div className="page-content">
          <section className="page-heading">
            <div>
              <div className="eyebrow">INCIDENT INTELLIGENCE</div>
              <h2>
                {selectedReport
                  ? `Investigation #${selectedReport.id}`
                  : "Incident Overview"}
              </h2>

              <p>
                {selectedReport
                  ? `Viewing saved report: ${selectedReport.filename}`
                  : "Investigate error patterns, identify candidate root events, and understand downstream service impact."}
              </p>

              {selectedReport && (
                <p>
                  Saved at {formatTime(selectedReport.created_at)}
                </p>
              )}
            </div>

            <div className="heading-badge">
              <Icon name="server" />
              <span>Log Analysis</span>
            </div>
          </section>

          {selectedReport && (
            <section className="analysis-card" style={{ marginBottom: "24px" }}>
              <div className="card-heading">
                <div className="card-title-icon cyan">
                  <Icon name="clock" />
                </div>

                <div>
                  <h4>Viewing a saved investigation</h4>
                  <p>
                    This report was retrieved from PostgreSQL using analysis ID {selectedReport.id}.
                  </p>
                </div>

                <button
                  className="history-refresh-button"
                  onClick={returnToOverview}
                >
                  Back to overview
                </button>
              </div>
            </section>
          )}

          {!selectedReport && (
            <section className="upload-panel" id="upload">
              <div className="upload-panel-heading">
                <div className="section-icon">
                  <Icon name="upload" />
                </div>
                <div>
                  <h3>Analyze incident logs</h3>
                  <p>Import a CSV file to begin a new investigation.</p>
                </div>
              </div>

              <div
                className={`dropzone ${dragging ? "dragging" : ""} ${file ? "has-file" : ""}`}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragging(false);

                  const droppedFile = e.dataTransfer.files[0];

                  if (droppedFile && droppedFile.name.toLowerCase().endsWith(".csv")) {
                    setFile(droppedFile);
                    setError("");
                  } else {
                    setError("Please upload a CSV file.");
                  }
                }}
              >
                <div className="upload-icon">
                  <Icon name="upload" />
                </div>

                <div className="dropzone-copy">
                  <strong>
                    {file ? file.name : "Drop your incident CSV here"}
                  </strong>
                  <span>
                    {file
                      ? `${(file.size / 1024).toFixed(1)} KB · Ready for analysis`
                      : "or select a file from your computer"}
                  </span>
                </div>

                <label className="browse-button">
                  Browse files
                  <input
                    type="file"
                    accept=".csv"
                    onChange={(e) => {
                      setFile(e.target.files[0] || null);
                      setError("");
                    }}
                  />
                </label>
              </div>

              <div className="upload-footer">
                <span className="file-hint">
                  <Icon name="check" />
                  CSV format
                </span>

                <button
                  className="primary-button"
                  onClick={analyzeIncidents}
                  disabled={loading || !file}
                >
                  {loading ? (
                    <>
                      <span className="spinner" />
                      Analyzing logs...
                    </>
                  ) : (
                    <>
                      Analyze incidents
                      <Icon name="arrow" />
                    </>
                  )}
                </button>
              </div>

              {error && (
                <div className="error-banner">
                  <Icon name="alert" />
                  {error}
                </div>
              )}
            </section>
          )}

          {loading && (
            <div className="loading-panel">
              <span className="spinner large" />
              <div>
                <strong>Processing incident logs</strong>
                <p>Grouping errors and evaluating service dependencies.</p>
              </div>
            </div>
          )}

          {reportLoading && (
            <div className="loading-panel">
              <span className="spinner large" />
              <div>
                <strong>Retrieving saved report</strong>
                <p>Loading investigation details from PostgreSQL.</p>
              </div>
            </div>
          )}

          {!result && !loading && !reportLoading && (
            <section className="empty-state">
              <div className="empty-illustration">
                <Icon name="analysis" />
              </div>
              <h3>Ready for your first investigation</h3>
              <p>
                Upload an incident log to view error clusters, candidate
                root events, and potential downstream impact.
              </p>
              <span className="empty-note">
                Analysis results will appear here
              </span>
            </section>
          )}

          {result && (
            <>
              <section className="results-heading" id="incidents">
                <div>
                  <div className="eyebrow">
                    {selectedReport ? "SAVED ANALYSIS REPORT" : "ANALYSIS RESULTS"}
                  </div>
                  <h3>Investigation Summary</h3>
                  <p>
                    {selectedReport
                      ? "Complete report retrieved from the database."
                      : "Overview of the uploaded log dataset."}
                  </p>
                </div>

                <div className="results-badge">
                  <Icon name="check" />
                  Analysis complete
                </div>
              </section>

              <section className="stats-grid">
                <div className="metric-card">
                  <div className="metric-top">
                    <span>Total log events</span>
                    <div className="metric-icon blue">
                      <Icon name="server" />
                    </div>
                  </div>
                  <strong className="metric-value">
                    {result.total_incidents ?? 0}
                  </strong>
                  <span className="metric-caption">Events in uploaded dataset</span>
                </div>

                <div className="metric-card">
                  <div className="metric-top">
                    <span>Error events</span>
                    <div className="metric-icon red">
                      <Icon name="alert" />
                    </div>
                  </div>
                  <strong className="metric-value">
                    {result.total_errors ?? 0}
                  </strong>
                  <span className="metric-caption">Events classified as errors</span>
                </div>

                <div className="metric-card">
                  <div className="metric-top">
                    <span>Error clusters</span>
                    <div className="metric-icon amber">
                      <Icon name="incidents" />
                    </div>
                  </div>
                  <strong className="metric-value">
                    {result.total_clusters ?? reports.length}
                  </strong>
                  <span className="metric-caption">Temporally grouped error events</span>
                </div>
              </section>

              <MLOverview result={result} />

              {reports.length === 0 && (
                <section className="empty-results">
                  No incident clusters were returned for this dataset.
                </section>
              )}

              {reports.map((report, index) => (
                <section className="incident-section" key={index}>
                  <div className="incident-heading">
                    <div>
                      <span className="incident-id">
                        INVESTIGATION {String(index + 1).padStart(3, "0")}
                      </span>
                      <h3>Incident Cluster {index + 1}</h3>
                    </div>

                    <span className="investigation-badge">
                      <span className="status-dot amber-dot" />
                      Under investigation
                    </span>
                  </div>

                  <div className="incident-summary-grid">
                    <div className="summary-item">
                      <span>Error events</span>
                      <strong>{report.error_count ?? 0}</strong>
                    </div>

                    <div className="summary-item">
                      <span>Affected services</span>
                      <strong>
                        {report.affected_services_count ?? report.services?.length ?? 0}
                      </strong>
                    </div>

                    <div className="summary-item">
                      <span>Cluster duration</span>
                      <strong>{report.duration_seconds ?? 0} sec</strong>
                    </div>
                  </div>

                  <MLAnomalyCard anomaly={report.ml_anomaly} />

                  <div className="analysis-grid">
                    <section className="analysis-card root-cause-card" id="root-cause">
                      <div className="card-heading">
                        <div className="card-title-icon red">
                          <Icon name="analysis" />
                        </div>
                        <div>
                          <h4>Candidate root event</h4>
                          <p>Earliest event in the detected cluster</p>
                        </div>
                      </div>

                      <div className="root-service">
                        <span className="root-label">SERVICE</span>
                        <strong>{report.candidate_root_service || "Unavailable"}</strong>
                      </div>

                      <div className="event-message">
                        <span>EVENT MESSAGE</span>
                        <p>{report.candidate_root_message || "No message available"}</p>
                      </div>

                      <div className="hypothesis-note">
                        <Icon name="alert" />
                        <p>
                          <strong>Hypothesis, not confirmation.</strong>
                          This candidate is selected using event timing.
                          Further investigation is required to establish causality.
                        </p>
                      </div>
                    </section>

                    <section className="analysis-card impact-card" id="impact">
                      <div className="card-heading">
                        <div className="card-title-icon cyan">
                          <Icon name="graph" />
                        </div>
                        <div>
                          <h4>Potential downstream impact</h4>
                          <p>Services identified through the dependency graph</p>
                        </div>
                      </div>

                      <div className="impact-flow">
                        <div className="flow-node root-node">
                          <span className="flow-node-icon">
                            <Icon name="server" />
                          </span>
                          <div>
                            <strong>{report.candidate_root_service || "Candidate service"}</strong>
                            <span>Candidate event source</span>
                          </div>
                          <span className="flow-status root-status">Root</span>
                        </div>

                        <div className="flow-connector">
                          <span />
                          <span className="flow-arrow">↓</span>
                          <span />
                        </div>

                        {(report.potential_downstream_impact || []).length > 0 ? (
                          report.potential_downstream_impact.map((service) => (
                            <div className="flow-node downstream-node" key={service}>
                              <span className="flow-node-icon">
                                <Icon name="server" />
                              </span>
                              <div>
                                <strong>{service}</strong>
                                <span>Potential downstream service</span>
                              </div>
                              <span className="flow-status impact-status">Impact</span>
                            </div>
                          ))
                        ) : (
                          <div className="no-impact">
                            No downstream services were identified.
                          </div>
                        )}
                      </div>

                      <div className="impact-footnote">
                        <span className="legend-dot cyan-dot" />
                        Potential dependency impact
                      </div>
                    </section>
                  </div>

                  <section className="analysis-card" style={{ marginBottom: "24px" }}>
                    <div className="card-heading">
                      <div className="card-title-icon cyan">
                        <Icon name="graph" />
                      </div>
                      <div>
                        <h4>Service Dependency Graph</h4>
                        <p>Visualize the candidate root service and potential downstream impact.</p>
                      </div>
                    </div>

                    <ServiceGraph report={report} />
                  </section>

                  <section className="analysis-card services-card">
                    <div className="card-heading">
                      <div className="card-title-icon blue">
                        <Icon name="server" />
                      </div>
                      <div>
                        <h4>Affected services</h4>
                        <p>Services present in this error cluster</p>
                      </div>
                      <span className="count-badge">
                        {(report.services || []).length} services
                      </span>
                    </div>

                    <div className="service-table">
                      <div className="service-table-header">
                        <span>Service name</span>
                        <span>Classification</span>
                      </div>

                      {(report.services || []).map((service) => (
                        <div className="service-row" key={service}>
                          <div className="service-name">
                            <span className="service-icon">
                              <Icon name="server" />
                            </span>
                            <strong>{service}</strong>
                          </div>

                          <span className="service-classification">
                            Affected service
                          </span>
                        </div>
                      ))}
                    </div>
                  </section>

                  <section className="analysis-card timeline-card">
                    <div className="card-heading">
                      <div className="card-title-icon blue">
                        <Icon name="clock" />
                      </div>
                      <div>
                        <h4>Incident time window</h4>
                        <p>Observed boundaries of the error cluster</p>
                      </div>
                    </div>

                    <div className="time-window">
                      <div>
                        <span>START TIME</span>
                        <strong>{formatTime(report.start_time)}</strong>
                      </div>

                      <div className="time-divider">
                        <Icon name="arrow" />
                      </div>

                      <div>
                        <span>END TIME</span>
                        <strong>{formatTime(report.end_time)}</strong>
                      </div>
                    </div>
                  </section>
                </section>
              ))}
            </>
          )}

          <section className="analysis-card history-section" id="history">
            <div className="card-heading history-heading">
              <div className="card-title-icon cyan">
                <Icon name="clock" />
              </div>
              <div>
                <h4>Previous Analyses</h4>
                <p>Saved investigation summaries retrieved from PostgreSQL</p>
              </div>
              <button
                className="history-refresh-button"
                onClick={loadHistory}
                disabled={historyLoading}
              >
                {historyLoading ? "Loading..." : "Refresh"}
              </button>
            </div>

            {historyError && (
              <div className="error-banner">
                <Icon name="alert" />
                {historyError}
              </div>
            )}

            {historyLoading ? (
              <div className="history-message">
                <span className="spinner" />
                Loading saved analyses...
              </div>
            ) : history.length === 0 ? (
              <div className="history-message">
                No saved analyses found. Upload a CSV and run an investigation to create one.
              </div>
            ) : (
              <div className="history-table-wrap">
                <div className="history-table-header">
                  <span>File</span>
                  <span>Events</span>
                  <span>Errors</span>
                  <span>Clusters</span>
                  <span>Saved at</span>
                </div>

                {history.map((item) => (
                  <div
                    className="history-table-row"
                    key={item.id}
                    onClick={() => loadReport(item.id)}
                    style={{ cursor: "pointer" }}
                    title={`Click to open saved report #${item.id}`}
                  >
                    <div className="history-filename">
                      <Icon name="server" />
                      <strong>{item.filename}</strong>
                    </div>
                    <span>{item.total_incidents}</span>
                    <span className="history-error-count">{item.total_errors}</span>
                    <span>{item.total_clusters}</span>
                    <span className="history-date">{formatTime(item.created_at)}</span>
                  </div>
                ))}
              </div>
            )}

            {reportLoading && (
              <div className="history-message">
                <span className="spinner" />
                Loading saved report...
              </div>
            )}
          </section>

          <footer className="page-footer">
            <span>ImpactTrace</span>
            <span>Incident Intelligence · MVP</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

export default App;
