# Agentic FacilityOps AI Platform 🏢

### AI-Powered Building Operations & Facility Intelligence System

An intelligent multi-agent AI platform designed to improve facility operations through energy monitoring, predictive maintenance, occupancy analytics, security intelligence, and cost optimization.

## 🎯 Key Features

- **Energy Intelligence:** Monitors electricity and water consumption, detects anomalies, and generates energy-saving recommendations.
- **Predictive Maintenance:** Monitors equipment health, predicts failure risks, estimates Remaining Useful Life (RUL), and generates maintenance recommendations.
- **Occupancy Intelligence:** Analyzes room utilization, generates occupancy heatmaps, and forecasts occupancy patterns.
- **Security Intelligence:** Monitors RFID access events, detects unauthorized access attempts, and generates security alerts.
- **Cost Optimization:** Identifies cost-saving opportunities and calculates estimated ROI and payback periods.
- **Multi-Agent Orchestration:** Coordinates five specialized AI agents and combines their operational insights.
- **Facility Health Score:** Calculates an explainable facility health score using weighted domain scores.
- **Executive Dashboard & Reports:** Provides operational KPIs, analytics, and CSV/PDF reports.

## 🚀 Project Milestones

| Milestone | Implementation |
|---|---|
| M1 | Energy Intelligence & Monitoring |
| M2 | Predictive Maintenance System |
| M3 | Occupancy & Security Intelligence |
| M4 | Cost Optimization, Multi-Agent Orchestration & Enterprise Deployment |

## 🛠️ Technology Stack

**Backend:** Python 3.11, FastAPI, SQLAlchemy

**Frontend:** React 18, Vite, Tailwind CSS, Recharts

**Databases:** MySQL, MongoDB

**AI/ML:** LangGraph, Scikit-learn, Isolation Forest, Gradient Boosting Regressor

**Deployment:** Docker, Docker Compose, Nginx

## 🏗️ System Architecture

The platform coordinates five specialized AI agents:

1. Energy Agent
2. Maintenance Agent
3. Occupancy Agent
4. Security Agent
5. Cost Optimization Agent

A centralized Facility Orchestrator combines their results and supports facility-level intelligence and decision-making.

## 📊 Facility Health Score

Weighted scoring model:

- Energy: 30%
- Equipment: 30%
- Occupancy: 20%
- Security: 20%

Scores are calculated on a scale of 0–100. Missing domain data is flagged and conservatively assigned a score of 50.

## 🏢 Supported Facilities

- **FAC-001:** Main Tech Tower – Floors 1–4
- **FAC-002:** Innovation & R&D Hub – Floors 1–2

## ⚙️ Setup & Installation

### 1. Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/agentic_ai_project.git
cd agentic_ai_project
```

### 2. Backend Setup

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Configure the required database credentials and environment variables in `.env` before starting the backend.

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 4. API Documentation

```text
http://localhost:8000/docs
```

## 🧪 Testing & Validation

Reported implementation results:

- Backend tests: **36 passed, 0 failed**
- Frontend production build: Successful
- Docker Compose configuration validation: Successful

## ⚠️ Current Limitations

- Occupancy and RFID events are simulated.
- Financial cost and savings figures are estimated using configured or simulated data.
- Live ERP, utility billing, and physical sensor integrations are not currently implemented.
- Docker deployment has been validated locally; external cloud deployment is not claimed.

## 🔮 Future Enhancements

- Real-time IoT and smart meter integration.
- Physical RFID hardware integration.
- Live ERP and utility billing integration.
- Cloud deployment.
- Automated alerts and maintenance ticket integration.

## 🏁 Project Outcome

An integrated AI-powered facility management platform combining machine learning, specialized AI agents, and multi-agent orchestration to improve operational efficiency, resource utilization, security, and cost management.

**Built with Python, FastAPI, React, LangGraph, Scikit-learn, MySQL, MongoDB, and Docker.**
