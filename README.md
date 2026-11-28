# OnionWatch

Smart Storage and Inventory Monitoring System Using AI

OnionWatch is a smart agricultural monitoring platform designed to track onion storage conditions in real time, detect spoilage risk, and help farmers make faster and safer storage decisions. The system combines sensor data collection, backend processing, AI-based prediction, and a user-friendly dashboard for operational monitoring.

## Features

- Real-time monitoring of storage environment conditions
- AI-powered spoilage and shelf-life prediction
- Farmer-specific authentication and protected inventory access
- Dashboard for storage health, alerts, and recommendations
- Historical data tracking for analysis and reporting
- Multi-language frontend support
- Redis support for caching / optional background data services
- Blynk Cloud integration for live environmental sensor polling

## Tech Stack

- Frontend: React, TypeScript, Vite, Tailwind CSS
- Backend: Node.js, Express.js
- Database: MySQL
- Caching / optional services: Redis
- AI Model: Python, TensorFlow/Keras, FastAPI
- Testing: Playwright

## Project Structure

```text
onionwatch-frontend-only/
├── backend/                 # Express API, auth, routes, database logic
├── frontend-only/           # React + Vite frontend
├── aimodel/                 # AI model and prediction service
├── tests/                   # E2E test specs
├── compose.yaml             # Redis container setup
├── package.json             # Root Playwright scripts
├── playwright.config.ts     # E2E testing config
├── README.md                # Project documentation
└── ...
```

## System Overview

The project follows a three-layer architecture:

1. Sensor and data acquisition layer
   - Reads live storage metrics such as temperature, humidity, moisture, and gas levels.
   - Blynk polling collects the current values and stores them in the backend flow.

2. Prediction and decision layer
   - The AI model analyzes the incoming conditions and estimates spoilage risk.
   - Recommendations are generated to support better storage actions.

3. User-facing monitoring layer
   - The frontend provides login, dashboard, spoilage insights, alerts, history, and profile sections.
   - Farmers can monitor their storage status and act on recommendations.

## Prerequisites

Before running the project, install:

- Node.js 18+
- npm
- Python 3.10+
- MySQL
- Redis (optional, or use Docker compose)

## Setting Up the Backend

From the project root:

```bash
cd backend
npm install
```

Create a `.env` file inside the `backend/` folder with values similar to:

```env
PORT=8080
ENABLE_REDIS=false
ENABLE_BLYNK_POLLER=false
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=onionwatch
JWT_SECRET=your_secret_key
```

Run the backend:

```bash
npm run dev
```

The API will be available at:

```text
http://localhost:8080/api
```

## Setting Up the Frontend

From the project root:

```bash
cd frontend-only
npm install
npm run dev
```

The frontend runs by default on:

```text
http://localhost:5173
```

## Running the AI Service

The model service is located in `aimodel/service`.

```bash
cd aimodel/service
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
# or .venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

If deployed in a cloud environment, the service can also be exposed using the instructions shown in `aimodel/service/README.md`.

## Redis Setup

A Redis container is provided in `compose.yaml`.

```bash
docker compose up -d
```

This starts Redis locally on:

```text
localhost:6379
```

## Testing

### Playwright E2E tests

```bash
npm install
npm run test:e2e
```

You can also launch the UI mode:

```bash
npm run test:e2e:ui
```

## Default App Flow

- User registers or logs in
- Authentication validates the session
- The dashboard loads storage data and alerts
- AI prediction logic determines spoilage risk
- Recommendations are displayed for storage decisions
- Historical records can be reviewed from the history section

## Notes

- The frontend expects the backend API at `http://localhost:8080/api`.
- If the backend is not running, the app will not load live data correctly.
- The Blynk poller and Redis integrations are optional depending on the environment configuration.
- The AI service may require the model files and relevant environment variables to be configured correctly before prediction requests work end-to-end.

## License

This project is licensed under the ISC license.

## Project Purpose

This solution is designed for smart onion storage management and supports a practical use case in agriculture and post-harvest monitoring. It focuses on both operational visibility and predictive intelligence to reduce spoilage and help farmers manage inventory better.
