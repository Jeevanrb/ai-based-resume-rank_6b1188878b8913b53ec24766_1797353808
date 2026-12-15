# Requirements Analysis & Cloud Architecture Specification

## 1. Problem Definition
Recruiters reviewing high volumes of unstructured PDF resumes face slow turnaround times, repetitive manual keyword checks, evaluation fatigue, and lack of instant candidate comparison. This platform automates resume ingestion, skill extraction, JD match scoring, ranking, and conversational candidate Q&A.

## 2. Functional Requirements
- **FR-01 Recruiter Authentication:** Register and log in via `bcrypt` password hashing and signed HS256 JWT tokens.
- **FR-02 Job Description Input:** Specify target job title and required technical skills.
- **FR-03 Multi-PDF Direct S3 Upload:** Upload multiple PDFs concurrently using time-limited S3 pre-signed PUT URLs.
- **FR-04 Event-Driven PDF Parsing:** Trigger `ResumeParserFunction` on S3 `ObjectCreated` events to extract candidate contact info, skills, and raw text.
- **FR-05 AI Match Scoring & Ranking:** Compute weighted match scores (80% skill match + 20% contextual overlap) and rank candidates.
- **FR-06 Screening Archive & Management:** View past sessions, reload leaderboards, and delete individual candidates or sessions.
- **FR-07 Domain-Scoped AI Assistant:** Answer recruitment queries (top match, skill search, gaps, interview questions) while redirecting off-topic prompts.

## 3. Non-Functional Requirements
- **NFR-01 Serverless Scalability:** Auto-scaling AWS Lambda, API Gateway, S3, and DynamoDB stack via AWS SAM.
- **NFR-02 Security:** Zero hardcoded credentials or persistent browser `localStorage` tokens; JWT verification on all `/resumes/*` routes.
- **NFR-03 Dual-Theme Responsive UI:** React + Vite + Tailwind + Framer Motion interface supporting Obsidian Gold dark mode and Porcelain Peach light mode.
- **NFR-04 Observability:** CloudWatch structured logging across all Lambda functions.

## 4. DynamoDB Schema & API Endpoints
- `UsersTable` (`PK: userEmail`)
- `CandidatesTable` (`PK: sessionId`, `SK: candidateId`)
- `HistoryTable` (`PK: userEmail`, `SK: sessionId`)
- Endpoints: `POST /auth/register`, `POST /auth/login`, `POST /resumes/upload-url`, `POST /resumes/analyze`, `GET /resumes/history`, `DELETE /resumes/history/{sessionId}`, `DELETE /resumes/candidate/{sessionId}/{candidateId}`, `POST /resumes/chat`
