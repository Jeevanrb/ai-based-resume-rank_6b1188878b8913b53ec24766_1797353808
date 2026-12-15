# M3. Milestone 3: Authentication, Resume Upload and Parsing
**Project:** AI-Based Resume Ranking and Candidate Filtering Platform (`ai-resume-ranker-stack`)

## Subtasks Covered
- **3.1. Build User Authentication (`backend/lambdas/auth/handler.py`):** Recruiter registration and sign-in endpoints using `bcrypt` password hashing, DynamoDB `UsersTable`, and HS256 JWT token generation.
- **3.2. Build Resume Upload and Parsing (`backend/lambdas/resume_parser/handler.py`):** Generates pre-signed Amazon S3 PUT URLs for secure client-side PDF uploads and processes S3 `ObjectCreated` events using `pypdf` to extract candidate name, email, phone number, technical skills, and raw text into DynamoDB `CandidatesTable`.

## Files Included
- `README.md` — Module 3 implementation guide
- `backend/lambdas/auth/handler.py` — Authentication Lambda source code
- `backend/lambdas/auth/requirements.txt` — Auth dependencies (`bcrypt`, `PyJWT`, `boto3`)
- `backend/lambdas/resume_parser/handler.py` — Pre-signed upload URL & S3 PDF parser Lambda source code
- `backend/lambdas/resume_parser/requirements.txt` — Parser dependencies (`pypdf`, `PyJWT`, `boto3`)
