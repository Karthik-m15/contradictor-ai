# Contradictor AI — Reality Score Engine

> Stop lying to yourself. Get a data-driven Reality Score for your life goals — backed by 24000+ verified Indian statistics.

![Tech Stack](https://img.shields.io/badge/BERT-NLP-blue) ![XGBoost](https://img.shields.io/badge/XGBoost-Gap%20Engine-orange) ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green) ![React](https://img.shields.io/badge/React-Frontend-61dafb) ![Gemini](https://img.shields.io/badge/Gemini-LLM-red)

---

## What It Does

Enter any life goal. The engine:
1. **Classifies** the domain (Education, Startup, Career, Finance, Fitness) using BERT
2. **Computes a Reality Score (0–100)** using XGBoost + real-world Indian statistics
3. **Explains** which factors drive the gap using SHAP values
4. **Generates feedback** in Brutal Mode (zero-bias) or Kind Mode (compassionate) via Gemini
5. **Builds an action plan** with 6 realistic, time-bound milestones

---

## Quickstart (Local Dev)

### Prerequisites
- Python 3.10+
- Docker Desktop (for PostgreSQL)
- Node.js 20+
- A Gemini API key (free at [aistudio.google.com](https://aistudio.google.com))

### 1. Clone & Setup Environment
```bash
git clone https://github.com/yourusername/ai-reality-engine.git
cd ai-reality-engine
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### 2. Start PostgreSQL
```bash
docker-compose up -d db
```

### 3. Install Python Dependencies
```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
```

### 4. Seed the Database
```bash
python data/seed_db.py
```

### 5. Start the Backend
```bash
uvicorn backend.main:app --reload --port 8000
```
→ Swagger UI: http://localhost:8000/docs

### 6. Start the Frontend
```bash
cd frontend
npm install
npm run dev
```
→ App: http://localhost:5173

---

## BERT Training (Google Colab)

1. Open [Google Colab](https://colab.research.google.com)
2. Upload `data/training_data.csv` and `ml/train_bert.py`
3. Run all cells (use GPU runtime for speed)
4. Download the `domain_classifier/` folder
5. Place it at `ml/models/domain_classifier/`

Without the trained model, the app automatically falls back to a zero-shot classifier.

---

## Project Structure

```
ai-reality-engine/
├── backend/           # FastAPI app
│   ├── main.py        # 5 API endpoints
│   ├── database.py    # SQLAlchemy models
│   ├── llm_feedback.py # Gemini API integration
│   ├── action_plan.py  # Milestone generator
│   └── stats_retrieval.py
├── ml/                # ML models
│   ├── classify.py    # BERT inference
│   ├── gap_engine.py  # XGBoost + SHAP
│   └── train_bert.py  # Training script (Colab)
├── data/
│   ├── stats.json     # 24000+ verified statistics
│   ├── training_data.csv # 2000 labeled goals
│   └── seed_db.py
├── frontend/          # React 18 + Vite
│   └── src/
│       ├── App.jsx
│       ├── api.js
│       └── components/
├── tests/
│   ├── test_gap_engine.py
│   └── test_integration.py
└── docker-compose.yml
```

---
## API Endpoints
| Method | Endpoint                     | Description                                                                           |
| ------ | ---------------------------- | ------------------------------------------------------------------------------------- |
| `GET`  | `/health`                    | Checks whether the backend service is running                                         |
| `POST` | `/analyze`                   | Accepts a user's goal, classifies its domain, and starts the reality analysis/session |
| `POST` | `/score`                     | Generates the Reality Score and supporting analysis for the goal                      |
| `POST` | `/explain`                   | Returns the explanation and contributing factors behind the analysis                  |
| `POST` | `/feedback`                  | Generates **Brutal** or **Kind** feedback based on the analysis                       |
| `POST` | `/plan`                      | Generates the user's Reality Path and recommended action plan                         |
| `POST` | `/stress-test`               | Runs the Decision Stress Test against the user's goal and assumptions                 |
| `POST` | `/scenario`                  | Evaluates alternative scenarios by changing relevant goal conditions                  |
| `POST` | `/chat/open`                 | Opens or initializes a Contradictor AI conversation                                   |
| `POST` | `/chat/greet`                | Generates the initial personalized Contradictor AI greeting                           |
| `POST` | `/chat/message`              | Sends a user message to Contradictor AI and returns a contextual response             |
| `GET`  | `/chat/history/{session_id}` | Retrieves the conversation history for an analysis session                            |

---

## Running Tests

```bash
# Unit tests (gap engine)
pytest tests/test_gap_engine.py -v

# Integration tests (full API)
pytest tests/test_integration.py -v

# All tests
pytest tests/ -v
```

---

## Deployment (Render.com)

1. Push to GitHub
2. Create a **Web Service** → connect repo → build command: `pip install -r requirements.txt` → start command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
3. Create a **Static Site** → build command: `cd frontend && npm install && npm run build` → publish: `frontend/dist`
4. Add environment variables in Render dashboard (from `.env.example`)

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Domain Classifier | `bert-base-uncased` (HuggingFace) |
| Gap Engine | XGBoost + SHAP |
| LLM Feedback | Google Gemini 1.5 Flash |
| Backend | FastAPI + SQLAlchemy |
| Database | PostgreSQL 15 |
| Frontend | React 18 + Vite |
| Container | Docker Compose |
| Deployment | Render.com |

---

*Built as part of a ML Empowerment 2.0 Hackathon. All statistics are sourced from verified Indian government reports, SEBI, NSE, UPSC, and academic publications.*
