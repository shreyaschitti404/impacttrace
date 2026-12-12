# ImpactTrace
### Change Impact Analysis & ML-Assisted Incident Intelligence

ImpactTrace is an incident intelligence platform that analyzes software incident logs, correlates related errors, identifies candidate root events, and estimates potential downstream service impact using a service dependency graph.

It combines traditional log analysis with machine learning to help investigate incident patterns, detect unusual clusters, and understand possible service-level consequences.

The project is a working end-to-end MVP featuring a Python analysis pipeline, FastAPI backend, PostgreSQL persistence, and interactive React dashboard.

## Key Features

### Incident Analysis
- **CSV Log Ingestion:** Upload incident logs for investigation.
- **Data Validation:** Parse timestamps and validate required fields.
- **Error Filtering:** Identify error-level events from incoming logs.
- **Temporal Correlation:** Group errors occurring within a configurable time window into incident clusters.
- **Incident Summarization:** Analyze cluster size, affected services, and incident duration.
- **Candidate Root Event Identification:** Select an early event within a cluster as a possible root event for further investigation.

### Service Dependency Intelligence
- **Dependency Graph Analysis:** Represent relationships between software services using a directed graph.
- **Downstream Impact Estimation:** Identify services that may be affected by a candidate root service.
- **Interactive Service Graph:** Visualize incident clusters, candidate root services, and potential dependency impact.

### Machine Learning Intelligence
- **Message Similarity:** TF-IDF vectorization and cosine similarity identify related incident messages.
- **Cluster Anomaly Detection:** Isolation Forest detects incident clusters with unusual characteristics.
- **Anomaly Indicators:** Display unusual cluster patterns and relative anomaly rankings in the dashboard.
- **Graceful Fallback:** Handle datasets with insufficient variation for meaningful anomaly detection.

### Dashboard & Persistence
- Interactive incident investigation dashboard built with React.
- Incident summaries, candidate root events, affected services, timelines, and dependency graphs.
- ML insights displayed alongside incident analysis results.
- PostgreSQL-backed analysis history.
- Retrieve saved reports and compare previous investigations.

## System Architecture

```text
                 Incident Logs (CSV)
                         |
                         v
              Data Ingestion & Validation
                         |
                         v
                   Error Filtering
                         |
                         v
              Temporal Error Correlation
                         |
                         v
               Incident Cluster Analysis
                         |
              +----------+----------+
              |                     |
              v                     v
    Candidate Root Event     ML Intelligence Layer
       Identification        - TF-IDF
              |              - Cosine Similarity
              |              - Isolation Forest
              v                     |
       Service Dependency           |
          Graph Analysis            |
              |                     |
              +----------+----------+
                         |
                         v
                 FastAPI Backend
                         |
              +----------+----------+
              |                     |
              v                     v
        PostgreSQL DB        React Dashboard
        Analysis History     Incident Reports
                             ML Insights
                             Service Graph
```

## Technology Stack

### Backend & Data Analysis
- Python 3.11+
- Pandas
- NumPy
- Scikit-learn
- NetworkX
- FastAPI
- SQLAlchemy
- PostgreSQL
- Uvicorn

### Frontend
- React
- Vite
- JavaScript
- CSS
- React Flow
- Dagre

### Testing & Development
- Pytest
- HTTPX
- Git
- GitHub
- Cursor / VS Code

## Project Structure

```text
ImpactTrace/
├── data/
│   ├── raw/
│   │   └── sample_incidents.csv
│   └── processed/
├── src/
│   ├── ingestion/
│   ├── processing/
│   ├── correlation/
│   ├── dependency/
│   ├── analysis/
│   └── models/
├── tests/
│   ├── test_api.py
│   └── test_ml.py
├── docs/
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── MLInsights.jsx
│   │   ├── MLInsights.css
│   │   └── ServiceGraph.jsx
│   ├── package.json
│   └── vite.config.js
├── api.py
├── database.py
├── models.py
├── requirements.txt
├── README.md
├── .gitignore
└── LICENSE
```

*The directory tree is a conceptual overview; individual module locations may vary by project version.*

## Getting Started

### Prerequisites

- Python 3.11 or newer
- Node.js and npm
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/shreyaschitti404/impacttrace.git
cd impacttrace
```

### 2. Set Up the Python Environment

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure the Database

Create a PostgreSQL database for ImpactTrace.

Configure the database connection using the environment variable and settings expected by the project's database configuration.

Keep credentials and environment-specific settings in a local `.env` file. Never commit database passwords, API keys, or other secrets to GitHub.

### 4. Start the Backend

From the project root:

```bash
uvicorn api:app --reload
```

The API will be available at:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

### 5. Start the Frontend

Open a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the frontend using the local URL provided by Vite, typically:

http://localhost:5173

### 6. Analyze Incident Logs

1. Open the ImpactTrace dashboard.
2. Upload an incident CSV file.
3. Click **Analyze Incidents**.
4. Review the incident summary, candidate root events, affected services, and potential downstream impact.
5. Explore ML insights and anomaly indicators.
6. Access saved reports through the analysis history.

## Input Data Format

ImpactTrace expects a CSV file containing the following columns:

| Column | Description |
|---|---|
| `timestamp` | Time at which the event occurred |
| `service` | Name of the software service |
| `incidenttype` | Event type or severity, such as INFO or ERROR |
| `message` | Description of the event or log message |

### Example

```csv
timestamp,service,incidenttype,message
2026-12-10 10:00:00,PaymentService,INFO,Payment request received
2026-12-10 10:00:05,PaymentService,ERROR,Database connection timeout
2026-12-10 10:00:07,CheckoutService,ERROR,Payment API unavailable
2026-12-10 10:00:10,OrderService,ERROR,Checkout request timeout
```

Service dependency information is maintained separately from the uploaded incident logs.

## Analysis Methodology

### 1. Temporal Error Correlation

Error events are grouped into incident clusters based on their temporal proximity.

This helps consolidate related log entries into investigation units rather than treating every error as an isolated event.

### 2. Candidate Root Event Identification

The current root event identification method uses event timing to select an early error within a cluster as a candidate root event.

This is a heuristic investigation aid, not a causal inference model. The earliest observed error may not be the actual cause of an incident.

### 3. Service Dependency Analysis

Services and their dependencies are represented as a directed graph.

The graph is used to estimate which services may be affected by a candidate root service through downstream dependency relationships.

The result represents potential impact, not confirmed propagation.

### 4. Message Similarity

TF-IDF converts incident messages into numerical feature representations.

Cosine similarity measures the similarity between message vectors, helping identify related error messages and incident patterns.

### 5. Cluster Anomaly Detection

Isolation Forest evaluates incident clusters using characteristics such as:
- Error event volume
- Number of affected services
- Cluster duration

The model identifies clusters that appear unusual relative to the other clusters in the analyzed dataset.

Anomaly rankings are relative to the uploaded dataset. They are not anomaly probabilities, model confidence values, or replacements for operational severity.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API health and root response |
| POST | `/analyze` | Analyze an uploaded incident CSV |
| GET | `/history` | Retrieve saved analysis history |
| GET | `/history/{analysis_id}` | Retrieve a specific saved report |
| GET | `/history/compare/{first_id}/{second_id}` | Compare two saved analyses |

Interactive endpoint testing is available through the FastAPI Swagger interface at `/docs`.

## Testing

### Backend Compilation

```bash
python -m compileall src api.py
```

### Backend Tests

```bash
python -m pytest -v
```

The test suite covers API behavior, CSV validation, message similarity, anomaly detection, and fallback behavior for insufficient or low-variation datasets.

### Frontend Production Build

```bash
cd frontend
npm run build
```

### Manual End-to-End Testing

- Upload a valid incident CSV.
- Verify incident cluster generation.
- Verify ML metadata and anomaly indicators.
- Confirm service dependency visualization.
- Confirm analysis history persistence.
- Retrieve a saved report.
- Compare two saved analyses.

## Current Limitations

- Candidate root events are heuristic suggestions and do not establish causality.
- Downstream impact represents graph-based potential impact, not confirmed service failure propagation.
- ML anomaly detection depends on the variation and volume of clusters in the uploaded dataset.
- Anomaly rankings are relative and should not be interpreted as probabilities.
- Model behavior and detection quality require evaluation on representative real-world incident datasets before operational use.

## Future Improvements

- More robust root cause inference using dependency-aware temporal analysis.
- Evaluation of ML performance on real incident datasets.
- Improved incident correlation using service topology and message semantics.
- Historical incident pattern learning.
- More advanced anomaly explanations and investigation recommendations.
- Real-time log ingestion and incident monitoring.
- Integration with observability and alerting systems.

## Project Status

**Working end-to-end MVP**

ImpactTrace currently supports incident log ingestion, temporal error clustering, candidate root event identification, dependency-based impact estimation, ML-assisted message correlation, cluster anomaly detection, an interactive dashboard, and persistent analysis history.

## Shreyas

Developed as a software engineering and machine learning project exploring incident intelligence, dependency-aware analysis, and automated investigation support.
