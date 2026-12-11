
import { useState } from "react";
import "./App.css";

function App() {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function analyzeIncidents() {
    if (!file) {
      setError("Please select a CSV file first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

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
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <header>
        <h1>ImpactTrace</h1>
        <p>Change Impact Analysis & Incident Intelligence</p>
      </header>

      <main>
        <section className="upload-card">
          <h2>Analyze Incident Logs</h2>
          <p>
            Upload a CSV file to detect errors and investigate their impact.
          </p>

          <input
            type="file"
            accept=".csv"
            onChange={(e) => setFile(e.target.files[0])}
          />

          <button onClick={analyzeIncidents} disabled={loading}>
            {loading ? "Analyzing..." : "Analyze Incidents"}
          </button>

          {error && <p className="error">{error}</p>}
        </section>

        {result && (
          <>
            <section className="stats">
              <div className="stat-card">
                <span>Total Incidents</span>
                <h2>{result.total_incidents}</h2>
              </div>

              <div className="stat-card">
                <span>Total Errors</span>
                <h2>{result.total_errors}</h2>
              </div>

              <div className="stat-card">
                <span>Error Clusters</span>
                <h2>{result.total_clusters}</h2>
              </div>
            </section>

            {result.incident_reports.map((report, index) => (
              <section className="report" key={index}>
                <h2>Incident Cluster {index + 1}</h2>

                <p>
                  <strong>Errors:</strong> {report.error_count}
                </p>

                <p>
                  <strong>Affected services:</strong>{" "}
                  {report.services.join(", ")}
                </p>

                <p>
                  <strong>Duration:</strong> {report.duration_seconds} seconds
                </p>

                <div className="root-event">
                  <h3>Candidate Root Event</h3>

                  <p>
                    <strong>Service:</strong> {report.candidate_root_service}
                  </p>

                  <p>
                    <strong>Message:</strong> {report.candidate_root_message}
                  </p>

                  <p className="note">
                    This is a timestamp-based hypothesis, not a confirmed root cause.
                  </p>
                </div>

                <div className="impact">
                  <h3>Potential Downstream Impact</h3>

                  {report.potential_downstream_impact.length > 0
                    ? report.potential_downstream_impact.map((service) => (
                        <span className="service-tag" key={service}>
                          {service}
                        </span>
                      ))
                    : <p>No downstream services identified.</p>}
                </div>
              </section>
            ))}
          </>
        )}
      </main>
    </div>
  );
}

export default App;
