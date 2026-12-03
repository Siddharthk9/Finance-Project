# FinPilot AI — Multi-Agent Intelligent Financial Management System

FinPilot AI is a full-stack personal finance management platform powered by **FastAPI**, **SQLAlchemy**, **LangGraph**, **Google Gemini**, **ChromaDB**, **PyMuPDF**, **Scikit-learn**, and **React + Vite + Tailwind CSS**.

## Architecture Highlights
- **LangGraph Multi-Agent Workflow (`backend/app/agents/`)**: A Supervisor Agent routes queries via conditional edges across 5 specialized agents (`ExpenseAnalysisAgent`, `BudgetPlanningAgent`, `SavingsGoalAgent`, `FinancialAdvisorAgent`, and `KnowledgeRAGAgent`), allowing collaborative multi-agent synthesis.
- **User-Isolated RAG (`backend/app/rag/`)**: Extracts PDFs with PyMuPDF, chunks text with LangChain, embeds chunks, and stores them in ChromaDB with strict `user_id` metadata filtering.
- **Machine Learning (`backend/app/ml/`)**:
  - `ExpensePredictor`: Ridge regression monthly expense forecasting with graceful fallback for sparse histories.
  - `ExpenseAnomalyDetector`: IsolationForest + category Z-score outlier flagging.
- **Database (`backend/app/models/`)**: SQLAlchemy ORM models for `Users`, `Categories`, `Income`, `Expenses`, `Budgets`, `SavingsGoals`, `Transactions`, `ChatHistory`, and `UploadedDocuments` — configured for SQLite in development and MySQL-ready via `DATABASE_URL` + Alembic.

## Quick Start

### 1. Backend
```bash
cd backend
copy .env.example .env   # Add GEMINI_API_KEY if using live Gemini calls
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Backend API docs: `http://127.0.0.1:8000/docs`

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend UI: `http://localhost:5173`

### 3. Tests
```bash
cd backend
python -m pytest -v
```
