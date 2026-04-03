# ContractGuard AI — Project Roadmap

## Phase 1: MVP Delivery (Current State)
- Base FastAPI and PostgreSQL Database orchestration.
- Integration of OpenAI API + Langchain.
- Initial pipeline flow: Upload PDF -> Extract Text -> Classify Clauses -> Grade Risk Levels -> Output Markdown Table.
- FAISS Memory index of fair standard clauses for simple L2 deviation checks.
- Docker-compose local instantiation for testing logic flows.

## Phase 2: Refinement & Advanced Parsing
- **Complex Tables & Signature Blocks**: Improve the PyMuPDF document parser to natively interpret HTML/Markdown tables inside an NDA or complex partnership agreement.
- **Improved OCR Pipelines**: Replace simple Tesseract bounding boxes with OCR tuned specifically for noisy faxes or blurry digital stamps.
- **Feedback Loop Integration**: Create endpoints allowing real users to manually adjust a misclassified clause or rate a risk explanation thumbs up/down, closing the loop to fine-tune future LLM prompts.

## Phase 3: SaaS Platform Evolution
- **Next.js Frontend Dashboard**: Build a React interface that drops PDFs in and instantly visualizes the Markdown table, complete with interactive "Accept Counter-Proposal" buttons.
- **Multitenant Architecture**: Adjust standard Redis logic and Celery routing to scale out across thousands of simultaneous organizational users. Strip standard DB calls and move fully into highly partitioned tenant schemas.
- **Third-Party Precedent Stores**: Hook the FAISS similarity search dynamically into live open legal repositories (e.g., EDGAR, court filings) instead of mapping solely to local JSON structures.

## Phase 4: Full Negotiation Autonomy
- **Contract Diffing Engine**: Generate two versions of a Word document simultaneously (`.docx`) showcasing exactly what lines ContractGuard AI successfully redlined.
- **Redline Email Bot**: Integrate with MS Graph or Google Workspace to auto-reply to opposing counsel with the generated counter-proposals injected via inline track changes.
