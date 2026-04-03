# ContractGuard AI

ContractGuard AI is a sophisticated legal-tech tool designed to act as an automated "Senior Corporate Lawyer", evaluating contracts to identify risks, hidden traps, and deviations from standard fair agreements.

## Features

- **Intelligent Document Parsing**: Uses PyMuPDF and Tesseract OCR to accurately extract text from both digital and scanned multi-page PDFs, preserving section headings and content structures.
- **Clause Extraction & Classification**: Applies LangChain semantic chunking and GPT-4o to analyze segments of your contract, classifying them intelligently (e.g., Indemnification, Force Majeure, IP).
- **Risk Scoring & Summarization**: Evaluates the risk severity (Low, Medium, High) of every extracted clause, provides a plain-English explanation of why a risk might be triggered, and offers a lawyer-grade, fair counter-proposal.
- **Precedent Comparison (Vector Memory)**: Leverages FAISS (Facebook AI Similarity Search) and OpenAI Embeddings to perform real-time deviation analysis against a bundled library of widely accepted standard fair clauses.
- **Robust API & Architecture**: Powered by an asynchronous FastAPI backend, supported by a PostgreSQL 16 database, Redis, and Celery for seamless background processing of large documents. Secures all routes with JWT authentication.

## System Architecture

The project contains a containerized orchestration.
- **FastAPI backend** handling incoming user uploads and queries.
- **Redis** as a broker for **Celery**, avoiding UI timeouts while waiting for long generation times.
- **Async PostgreSQL** for maintaining records of Users, Contracts, classified Clauses, and full Risk Reports.
- **FAISS index** loaded in memory for ultra-fast deviation scoring.

## Setup & Execution

### Pre-requisites
- Docker and Docker Compose installed
- An active OpenAI API Key

### Running Locally

1. Create your `.env` from template:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and fill in `OPENAI_API_KEY`.
3. Build and spin up the Docker network:
   ```bash
   docker-compose up --build
   ```
4. Access the API on `http://localhost:8000/docs`.

### Using the API Flow

1. `POST /auth/register` to register a new user account.
2. `POST /auth/login` to retrieve your JWT `access_token`.
3. Ensure authorization in Swagger (or via headers `Authorization: Bearer <token>`).
4. `POST /api/upload-contract` with a sample PDF contract to analyze. Save the returned `contract_id`.
5. `GET /api/status/{contract_id}` to poll until the background task completes.
6. `GET /api/get-report/{contract_id}` to retrieve your generated Risk Report Markdown payload.

## Legal Tech Use Cases
ContractGuard AI bridges the gap between complex legal jargon and everyday business owners by translating risky indemnities and stringent termination clauses into readily actionable counter-proposals.
