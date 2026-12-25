# M4. Milestone 4: AI Analysis, Chatbot, History and Dashboard
**Project:** AI-Based Resume Ranking and Candidate Filtering Platform (`ai-resume-ranker-stack`)

## Subtasks Covered
- **4.1. Build AI Resume Analysis and History (`backend/lambdas/ai_ranker/handler.py`):** Evaluates parsed resumes against Job Descriptions (80% skill match + 20% contextual overlap), persists ranked results in DynamoDB `HistoryTable`, and provides screening history retrieval and deletion endpoints.
- **4.2. Build the Chatbot and Dashboard (`frontend/src/App.jsx`, `frontend/src/index.css`):** Intent-aware Resume AI Assistant (top candidate, skill comparison, gap analysis, contact lookup, interview questions, and domain guardrails) paired with a dual-theme (Obsidian Gold & Porcelain Peach) interactive React dashboard.

## Files Included
- `README.md` — Module 4 AI ranking, chatbot, and dashboard guide
- `backend/lambdas/ai_ranker/handler.py` — AI ranking, history CRUD, and smart chatbot Lambda handler
- `backend/lambdas/ai_ranker/requirements.txt` — Ranker dependencies (`boto3`, `PyJWT`)
- `frontend/src/App.jsx` — Complete React dashboard, dual-theme switcher, interactive tile grid, and AI assistant
- `frontend/src/index.css` — CSS custom properties and frosted glass styles for Gold Dark & Peach Light modes
