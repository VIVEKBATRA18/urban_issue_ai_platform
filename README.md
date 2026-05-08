# Urban Issue AI Platform

This repository contains:

- a React + Vite frontend in `src/`
- a FastAPI backend in `app/`

The frontend expects the backend at `http://localhost:8000`.

## Why it was not running

The repo was missing the files and setup instructions needed to start both sides:

- no JavaScript dependencies were installed
- no Python dependency file existed for the FastAPI backend
- the README still contained the default Vite template instead of project-specific startup steps

## Prerequisites

Install these locally before starting:

- Node.js 20+ and npm
- Python 3.12

## Frontend setup

From the repository root:

```powershell
npm install
npm run dev
```

The frontend will start on the Vite dev server, usually `http://localhost:5173`.

## Backend setup

Create and activate a virtual environment, then install the backend dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
.venv\\Scripts\\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

You can also use the helper script from `package.json` after the virtual environment has been created:

```powershell
npm run dev:backend
```

The backend health endpoint should then be available at `http://localhost:8000/health`.

## Notes

- On first backend startup, the app may create `data/` sample images and `app/artifacts/` model files automatically.
- Admin defaults come from [app/utils/constants.py](C:\Users\vivek\OneDrive\Desktop\PRACTICUM\URBAN-ISSUE-AI-PLATFORM-COMPLETE-2.O-da9273c1387ebb62b856032bc6785d0d7131d7f6\app\utils\constants.py):
  - email: `admin@urbanissues.local`
  - password: `ChangeMe@123`
- The backend uses TensorFlow, so the initial install can take a while.

## Recommended startup order

1. Start the backend.
2. Start the frontend.
3. Open the frontend in the browser and verify the backend with `/health`.
