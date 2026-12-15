# M6. Milestone 6: Testing and Deployment with AWS SAM
**Project:** AI-Based Resume Ranking and Candidate Filtering Platform (`ai-resume-ranker-stack`)

## Subtasks Covered
- **6.1. Test the Platform (`tests/test_end_to_end.py`):** Automated API and unit verification covering registration, JWT login, S3 pre-signed upload URL generation, candidate scoring/ranking, and domain-scoped AI chatbot responses.
- **6.2. Deploy with AWS SAM (`scripts/deploy.bat`):** Build and deploy backend Lambda functions and API Gateway via AWS SAM (`ai-resume-ranker-stack` in `us-east-1`), build the React production bundle (`npm run build`), and sync static assets to Amazon S3 (`http://ai-resume-ranker-web-390402461827.s3-website-us-east-1.amazonaws.com`).

## Files Included
- `README.md` — Deployment and end-to-end verification instructions
- `scripts/deploy.bat` — Windows AWS SAM + S3 static website deployment script
- `tests/test_end_to_end.py` — End-to-end REST API verification test suite
