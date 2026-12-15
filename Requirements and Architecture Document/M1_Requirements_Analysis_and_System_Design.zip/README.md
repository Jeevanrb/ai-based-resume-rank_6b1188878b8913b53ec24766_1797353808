# M1. Milestone 1: Requirements Analysis and System Design
**Project:** AI-Based Resume Ranking and Candidate Filtering Platform (`ai-resume-ranker-stack`)
**Assignee:** Jeevan Ramesh

## Subtasks Covered
- **1.1. Define the Problem and Requirements:** Functional (`FR-01` to `FR-07`) and Non-Functional (`NFR-01` to `NFR-04`) specifications addressing slow, repetitive, and inconsistent manual resume screening.
- **1.2. Design the Cloud Architecture:** Serverless AWS topology using Amazon S3 (static website & resume object store), API Gateway (`/Prod`), AWS Lambda (Python 3.13), and DynamoDB (`UsersTable`, `CandidatesTable`, `HistoryTable`) orchestrated via AWS SAM.

## Files Included
- `README.md` — Milestone 1 overview and requirements summary
- `docs/requirements_and_architecture.md` — Full Problem Definition, FR/NFR matrix, DynamoDB schema, and REST API specification
- `architecture/architecture_diagram.mmd` — Mermaid system architecture and end-to-end screening sequence diagrams
