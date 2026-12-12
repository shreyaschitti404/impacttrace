
import ServiceGraph from "./ServiceGraph";
import { useEffect, useState } from "react";
import "./App.css";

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

function severityClass(severity) {
  return `severity-badge severity-${(severity || "unknown").toLowerCase()}`;
}

function getOverallSeverity(reports) {
  const severityOrder = {
    Low: 1,
    Medium: 2,
    High: 3,
    Critical: 4,
  };

  if (!reports || reports.length === 0) return "Low";

  return reports.reduce((highest, report) => {
    const current = report.severity || "Low";

    return (severityOrder[current] || 0) >
      (severityOrder[highest] || 0)
      ? current
      : highest;
  }, "Low");
}

function getReportSeverity(report) {
  return report?.analysis_result?.overall_severity ||
    getOverallSeverity(report?.analysis_result?.incident_reports || []);
}

function getReportServices(report) {
  const reports = report?.analysis_result?.incident_reports || [];

  return [
    ...new Set(
      reports.flatMap((item) => item.services || [])
    )
  ];
}

function getReportRoots(report) {
  const reports = report?.analysis_result?.incident_reports || [];

  return [
    ...new Set(
      reports
        .map((item) => item.candidate_root_service)
        .filter(Boolean)
    )
  ];
}

function App() {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  const [history, setHistory] = useState([]);
  const [severityFilter, setSeverityFilter] = useState("All");
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState("");

  const [selectedReport, setSelectedReport] = useState(null);
  const [reportLoading, setReportLoading] = useState(false);

  const [compareFirst, setCompareFirst] = useState("");
  const [compareSecond, setCompareSecond] = useState("");
  const [comparison, setComparison] = useState(null);
  const [comparisonLoading, setComparisonLoading] = useState(false);
  const [comparisonError, setComparisonError] = useState("");

  function formatTime(value) {
    if (!value) return "Not available";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return value;

    return date.toLocaleString([], {
      dateStyle: "medium",
      timeStyle: "medium",
    });
  }

  function exportReport() {
    if (!result) {
      setError("No analysis report is available to export.");
      return;
    }

    const exportData = selectedReport
      ? {
          analysis_id: selectedReport.id,
          filename: selectedReport.filename,
          saved_at: selectedReport.created_at,
          analysis_result: result,
        }
      : {
          exported_at: new Date().toISOString(),
          analysis_result: result,
        };

    const blob = new Blob([JSON.stringify(exportData, null, 2)], {
      type: "application/json",
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    const baseName = selectedReport
      ? selectedReport.filename.replace(/\.csv$/i, "")
      : "impacttrace_analysis";

    link.href = url;
    link.download = `${baseName}_report.json`;

    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    URL.revokeObjectURL(url);
  }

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

  async function compareReports() {
    if (!compareFirst || !compareSecond) {
      setComparisonError("Select two investigations to compare.");
      return;
    }

    if (compareFirst === compareSecond) {
      setComparisonError("Select two different investigations.");
      return;
    }

    setComparisonLoading(true);
    setComparisonError("");
    setComparison(null);

    try {
      const [responseA, responseB] = await Promise.all([
        fetch(`http://127.0.0.1:8000/history/${compareFirst}`),
        fetch(`http://127.0.0.1:8000/history/${compareSecond}`)
      ]);

      const [reportA, reportB] = await Promise.all([
        responseA.json(),
        responseB.json()
      ]);

      if (!responseA.ok) {
        throw new Error(reportA.detail || "Unable to load first report.");
      }

      if (!responseB.ok) {
        throw new Error(reportB.detail || "Unable to load second report.");
      }

      const resultA = reportA.analysis_result || {};
      const resultB = reportB.analysis_result || {};

      const severityA = getReportSeverity(reportA);
      const severityB = getReportSeverity(reportB);

      const servicesA = getReportServices(reportA);
      const servicesB = getReportServices(reportB);

      const rootsA = getReportRoots(reportA);
      const rootsB = getReportRoots(reportB);

      setComparison({
        first: {
          id: reportA.id,
          filename: reportA.filename,
          created_at: reportA.created_at,
          total_incidents: resultA.total_incidents ?? 0,
          total_errors: resultA.total_errors ?? 0,
          total_clusters: resultA.total_clusters ?? 0,
          severity: severityA,
          root_causes: rootsA,
          affected_services: servicesA
        },
        second: {
          id: reportB.id,
          filename: reportB.filename,
          created_at: reportB.created_at,
          total_incidents: resultB.total_incidents ?? 0,
          total_errors: resultB.total_errors ?? 0,
          total_clusters: resultB.total_clusters ?? 0,
          severity: severityB,
          root_causes: rootsB,
          affected_services: servicesB
        }
      });
    } catch (err) {
      setComparisonError(err.message || "Unable to compare investigations.");
    } finally {
      setComparisonLoading(false);
    }
  }

  useEffect(() => {
    loadHistory();
  }, []);

  const reports = result?.incident_reports || [];

  const filteredHistory = history.filter((item) => {
    if (severityFilter === "All") return true;
    return item.severity === severityFilter;
  });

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

          <a className="nav-item" href="#history">
            <Icon name="clock" />
            <span>Analysis History</span>
          </a>

          <a className="nav-item" href="#comparison">
            <Icon name="analysis" />
            <span>Compare Reports</span>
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
                <p>Saved at {formatTime(selectedReport.created_at)}</p>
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
              <h3>Ready for your next investigation</h3>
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
                  <div style={{ marginTop: "12px" }}>
                    <span className={severityClass(getOverallSeverity(reports))}>
                      Overall severity: {getOverallSeverity(reports)}
                    </span>
                  </div>
                </div>

                <div className="results-badge">
                  <Icon name="check" />
                  Analysis complete
                </div>

                <button className="history-refresh-button" onClick={exportReport}>
                  Export Report ↓
                </button>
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

                    <div style={{ display: "flex", gap: "10px", alignItems: "center", flexWrap: "wrap" }}>
                      <span className={severityClass(report.severity)}>
                        {report.severity || "Unknown"} Severity
                      </span>
                      <span className="investigation-badge">
                        <span className="status-dot amber-dot" />
                        Under investigation
                      </span>
                    </div>
                  </div>

                  {report.severity_reasons?.length > 0 && (
                    <div className="severity-reasons">
                      <strong>Severity rationale</strong>
                      <div>
                        {report.severity_reasons.map((reason, reasonIndex) => (
                          <span key={reasonIndex}>{reason}</span>
                        ))}
                      </div>
                    </div>
                  )}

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
                      <div className="card-title-icon red">
                        <Icon name="analysis" />
                      </div>
                      <div>
                        <h4>Ranked Root Cause Candidates</h4>
                        <p>
                          Heuristic ranking using event timing and service dependency position.
                          Rankings are candidates, not confirmed causes.
                        </p>
                      </div>
                    </div>

                    {(report.root_cause_candidates || []).length > 0 ? (
                      <div style={{ display: "grid", gap: "14px" }}>
                        {report.root_cause_candidates.map((candidate) => (
                          <div
                            key={`${candidate.rank}-${candidate.service}-${candidate.timestamp}`}
                            style={{
                              background: "#0b1018",
                              border: "1px solid #263244",
                              borderRadius: "12px",
                              padding: "18px"
                            }}
                          >
                            <div
                              style={{
                                display: "flex",
                                justifyContent: "space-between",
                                alignItems: "center",
                                gap: "12px",
                                flexWrap: "wrap",
                                marginBottom: "12px"
                              }}
                            >
                              <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                                <span
                                  style={{
                                    background: candidate.rank === 1 ? "#451a1a" : "#16212f",
                                    color: candidate.rank === 1 ? "#fca5a5" : "#93c5fd",
                                    border: `1px solid ${candidate.rank === 1 ? "#ef4444" : "#334155"}`,
                                    borderRadius: "10px",
                                    padding: "7px 11px",
                                    fontSize: "12px",
                                    fontWeight: 700
                                  }}
                                >
                                  Rank #{candidate.rank}
                                </span>
                                <strong style={{ color: "#e2e8f0", fontSize: "15px" }}>
                                  {candidate.service || "Unknown service"}
                                </strong>
                              </div>
                              <span
                                style={{
                                  color: "#f8fafc",
                                  background: "#1e293b",
                                  borderRadius: "8px",
                                  padding: "6px 10px",
                                  fontSize: "12px",
                                  fontWeight: 700
                                }}
                              >
                                Score: {((candidate.candidate_score ?? 0) * 100).toFixed(1)}%
                              </span>
                            </div>

                            <p style={{ color: "#cbd5e1", margin: "0 0 10px", fontSize: "13px" }}>
                              {candidate.message || "No event message available"}
                            </p>

                            <p style={{ color: "#94a3b8", margin: "0 0 14px", fontSize: "12px" }}>
                              Event time: {formatTime(candidate.timestamp)}
                            </p>

                            <div style={{ display: "flex", gap: "16px", flexWrap: "wrap", marginBottom: "12px" }}>
                              <span style={{ color: "#94a3b8", fontSize: "12px" }}>
                               Temporal score: <strong style={{ color: "#38bdf8" }}>
                                  {((candidate.temporal_score ?? 0) * 100).toFixed(1)}%
                            </strong>
                             </span>

                             <span style={{ color: "#94a3b8", fontSize: "12px" }}>
                               Dependency score: <strong style={{ color: "#a78bfa" }}>
                                  {((candidate.dependency_score ?? 0) * 100).toFixed(1)}%
                                </strong>
                            </span>

                              <span style={{ color: "#94a3b8", fontSize: "12px" }}>
                                Frequency score: <strong style={{ color: "#fbbf24" }}>
                                  {((candidate.frequency_score ?? 0) * 100).toFixed(1)}%
                                </strong>
                              </span>
                            </div>

                            {candidate.score_explanation && (
                              <div className="score-explanation">
                                <strong>Weighted score breakdown</strong>

                                <span>
                                  Temporal contribution:{" "}
                                  {((candidate.score_explanation.temporal_contribution ?? 0) * 100).toFixed(1)}%
                                </span>

                                <span>
                                  Dependency contribution:{" "}
                                  {((candidate.score_explanation.dependency_contribution ?? 0) * 100).toFixed(1)}%
                                </span>

                                <span>
                                  Frequency contribution:{" "}
                                  {((candidate.score_explanation.frequency_contribution ?? 0) * 100).toFixed(1)}%
                                </span>
                              </div>
                            )}

                            {(candidate.reasons || []).length > 0 ? (
                              <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                                {candidate.reasons.map((reason, reasonIndex) => (
                                  <span
                                    key={reasonIndex}
                                    style={{
                                      color: "#cbd5e1",
                                      background: "#172033",
                                      border: "1px solid #334155",
                                      borderRadius: "20px",
                                      padding: "6px 10px",
                                      fontSize: "11px"
                                    }}
                                  >
                                    {reason}
                                  </span>
                                ))}
                              </div>
                            ) : (
                              <span style={{ color: "#64748b", fontSize: "12px" }}>
                                No additional ranking explanation was returned.
                              </span>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="no-impact">
                        No ranked candidates are available in this report.
                      </div>
                    )}

                    <div className="hypothesis-note" style={{ marginTop: "16px" }}>
                      <Icon name="alert" />
                      <p>
                        <strong>Heuristic ranking, not causal confidence.</strong>
                        Scores combine temporal precedence (45%), downstream dependency reach (35%),
                        and relative event frequency (20%). These are ranking scores, not calibrated
                        probabilities that a service caused the incident.
                      </p>
                    </div>
                  </section>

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

            <div className="history-filter">
              <label htmlFor="severity-filter">Filter by severity</label>
              <select
                id="severity-filter"
                value={severityFilter}
                onChange={(event) => setSeverityFilter(event.target.value)}
              >
                <option value="All">All severities</option>
                <option value="Critical">Critical</option>
                <option value="High">High</option>
                <option value="Medium">Medium</option>
                <option value="Low">Low</option>
              </select>

              <span className="history-filter-count">
                Showing {filteredHistory.length} of {history.length} analyses
              </span>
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
            ) : filteredHistory.length === 0 ? (
              <div className="history-message">
                No saved analyses match the selected severity.
              </div>
            ) : (
              <div className="history-table-wrap">
                <div className="history-table-header">
                  <span>File</span>
                  <span>Events</span>
                  <span>Errors</span>
                  <span>Clusters</span>
                  <span>Severity</span>
                  <span>Saved at</span>
                </div>

                {filteredHistory.map((item) => (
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
                    <span>
                      <span className={severityClass(item.severity)}>
                        {item.severity || "Unknown"}
                      </span>
                    </span>
                    <span className="history-date">{formatTime(item.created_at)}</span>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="analysis-card" id="comparison" style={{ marginTop: "24px" }}>
            <div className="card-heading">
              <div className="card-title-icon cyan">
                <Icon name="analysis" />
              </div>
              <div>
                <h4>Compare Investigations</h4>
                <p>
                  Compare historical incident counts, severity, root causes,
                  and affected services across two saved reports.
                </p>
              </div>
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                gap: "12px",
                marginTop: "16px"
              }}
            >
              <select
                value={compareFirst}
                onChange={(event) => setCompareFirst(event.target.value)}
              >
                <option value="">Select first investigation</option>
                {history.map((item) => (
                  <option key={item.id} value={item.id}>
                    #{item.id} - {item.filename}
                  </option>
                ))}
              </select>

              <select
                value={compareSecond}
                onChange={(event) => setCompareSecond(event.target.value)}
              >
                <option value="">Select second investigation</option>
                {history.map((item) => (
                  <option key={item.id} value={item.id}>
                    #{item.id} - {item.filename}
                  </option>
                ))}
              </select>
            </div>

            <button
              className="primary-button"
              style={{ marginTop: "16px" }}
              onClick={compareReports}
              disabled={comparisonLoading}
            >
              {comparisonLoading ? "Comparing..." : "Compare Reports"}
            </button>

            {comparisonError && (
              <div className="error-banner" style={{ marginTop: "16px" }}>
                <Icon name="alert" />
                {comparisonError}
              </div>
            )}

            {comparison && (
              <div style={{ marginTop: "24px" }}>
                <h4>Comparison Results</h4>

                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
                    gap: "16px"
                  }}
                >
                  {[comparison.first, comparison.second].map((report) => (
                    <div
                      key={report.id}
                      style={{
                        background: "#111827",
                        border: "1px solid #334155",
                        borderRadius: "12px",
                        padding: "18px"
                      }}
                    >
                      <h4>Investigation #{report.id}</h4>

                      <p style={{ color: "#94a3b8", fontSize: "12px" }}>
                        {report.filename}
                      </p>

                      <span className={severityClass(report.severity)}>
                        Severity: {report.severity}
                      </span>

                      <div style={{ marginTop: "16px", display: "grid", gap: "10px" }}>
                        <div>Total events: <strong>{report.total_incidents}</strong></div>
                        <div>Error events: <strong>{report.total_errors}</strong></div>
                        <div>Error clusters: <strong>{report.total_clusters}</strong></div>
                      </div>

                      <div style={{ marginTop: "18px" }}>
                        <strong>Root cause candidates</strong>

                        {report.root_causes.length > 0 ? (
                          report.root_causes.map((service) => (
                            <div key={service} style={{ marginTop: "8px" }}>
                              {service}
                            </div>
                          ))
                        ) : (
                          <p style={{ color: "#64748b" }}>No candidates available</p>
                        )}
                      </div>

                      <div style={{ marginTop: "18px" }}>
                        <strong>Affected services</strong>

                        {report.affected_services.length > 0 ? (
                          report.affected_services.map((service) => (
                            <div key={service} style={{ marginTop: "8px" }}>
                              {service}
                            </div>
                          ))
                        ) : (
                          <p style={{ color: "#64748b" }}>No services recorded</p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>

                <div
                  style={{
                    marginTop: "16px",
                    padding: "16px",
                    background: "#172033",
                    borderRadius: "10px"
                  }}
                >
                  <strong>Changes between reports</strong>

                  <p>
                    Event count change:{" "}
                    {comparison.second.total_incidents -
                      comparison.first.total_incidents}
                  </p>

                  <p>
                    Error count change:{" "}
                    {comparison.second.total_errors -
                      comparison.first.total_errors}
                  </p>

                  <p>
                    Cluster count change:{" "}
                    {comparison.second.total_clusters -
                      comparison.first.total_clusters}
                  </p>

                  <p>
                    Severity changed:{" "}
                    {comparison.first.severity !== comparison.second.severity
                      ? `${comparison.first.severity} → ${comparison.second.severity}`
                      : "No change"}
                  </p>
                </div>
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
