# Recomp AI - Full Stack

A comprehensive system for multi-source subtitle orchestration, AI-driven transcription (WhisperX), face tracking, and semantic search.

## Structure

- `frontend/`: Next.js 16 + Tailwind + ShadCN. Orchestrates the UI and data.
- `backend/`: FastAPI + Python. Heavy media processing and semantic core.
- `backend/core/`: The original `recomp_ai` retrieval logic.

## Setup

### Prerequisites
- MongoDB running locally at `mongodb://localhost:27017`.
- Node.js (v20+) and Python (v3.10+).

### 1. Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

### 2. Frontend
```bash
cd frontend
npm install
npx prisma generate
npm run dev
```

## Features
- **Intelligent Ingestion**: Deduplicates every sentence into a global `TextDictionary`.
- **Hybrid Search**: Combines FAISS semantic search with BM25 keyword matching.
- **AI Jobs**: Automated WhisperX transcription and Face Tracking (simulated in background).
- **Dashboard**: Track management and sequence building (in progress).
