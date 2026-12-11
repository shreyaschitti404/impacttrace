# ImpactTrace
### Change Impact Analysis & Incident Intelligence

ImpactTrace is an incident intelligence platform designed to analyze software incident logs, correlate related errors, identify candidate root events, and estimate potential downstream service impact using a dependency graph.

The project currently implements a working end-to-end MVP with a Python analysis pipeline, FastAPI backend, and React frontend.

## Features

- **Incident Log Ingestion:** Upload incident logs in CSV format.
- **Data Validation:** Parse timestamps, validate required fields, and remove invalid records.
- **Error Filtering:** Identify error-level incidents from incoming logs.
- **Temporal Correlation:** Group errors occurring within a configurable time window into incident clusters.
- **Incident Summarization:** Analyze cluster size, affected services, and incident duration.
- **Candidate Root Event Identification:** Identify the earliest error in a cluster as a potential root event.
- **Service Dependency Analysis:** Use a directed dependency graph to estimate potential downstream impact.
- **Interactive Dashboard:** Upload logs and view analysis results through a React frontend.

## Architecture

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
        v
Candidate Root Event Identification
        |
        v
Service Dependency Analysis
        |
        v
FastAPI Backend
        |
        v
React Dashboard
```

## Tech Stack

### Backend & Data Analysis
- Python
- Pandas
- NumPy
- Scikit-learn
- NetworkX
- FastAPI
- Uvicorn

### Frontend
- React
- Vite
- JavaScript
- CSS

### Development Tools
- Git
- GitHub
- VS Code

## Project Structure

```text
ImpactTrace/
├── data/
│   ├── raw/
│   │   └── sample_incidents.csv
│   └── processed/
├── notebooks/
├── src/
│   ├── ingestion/
│   ├── processing/
│   │   └── incident_processor.py
│   ├── correlation/
│   ├── dependency/
│   │   └── service_graph.py
│   ├── analysis/
│   │   ├── incident_analyzer.py
│   │   └── root_cause_analysis.py
│   └── models/
├── tests/
├── docs/
├── frontend/
│   └── src/
├── api.py
├── requirements.txt
├── README.md
├── .gitignore
└── LICENSE
```

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js and npm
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
.venv\Scripts\Activate.ps1
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

### 3. Start the Backend

From the project root:

```bash
uvicorn api:app --reload
```

The API will be available at:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

### 4. Start the Frontend

Open a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the frontend in your browser:

http://localhost:5173

### 5. Analyze Incident Logs

Upload the sample CSV file:

`data/raw/sample_incidents.csv`

Click **Analyze Incidents** to view the generated report.

## Input Data Format

ImpactTrace currently expects a CSV file containing the following columns:

| Column | Description |
|---|---|
| timestamp | Time at which the event occurred |
| service | Name of the affected software service |
| incidenttype | Event severity or type, such as INFO or ERROR |
| message | Description of the incident or event |

Example:

```csv
timestamp,service,incidenttype,message
2026-12-10 10:00:00,PaymentService,INFO,Payment request received
2026-12-10 10:00:05,PaymentService,ERROR,Database connection timeout
2026-12-10 10:00:07,CheckoutService,ERROR,Payment API unavailable
2026-12-10 10:00:10,OrderService,ERROR,Checkout request timeout
```

## Current Analysis Method

The current MVP uses temporal correlation to group errors based on their proximity in time.

The earliest
