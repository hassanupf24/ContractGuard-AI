import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.db.session import get_db
from app.db.models import User, Contract, Clause, RiskReport
from app.api.auth import get_current_user
from app.services.document_parser import extract_text_from_pdf
from app.tasks.analysis_pipeline import analyze_contract_task
from app.services.risk_analyzer import generate_markdown_report
from app.services.redline_generator import generate_redlined_docx
from fastapi.responses import FileResponse

router = APIRouter()

@router.post("/upload-contract")
async def upload_contract(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Endpoint to upload a PDF contract for analysis.
    """
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, f"{current_user.id}_{file.filename}")
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Extract text immediately so we can store it
    try:
        raw_text, page_count = extract_text_from_pdf(file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {str(e)}")
        
    contract = Contract(
        user_id=current_user.id,
        filename=file.filename,
        file_path=file_path,
        raw_text=raw_text,
        page_count=page_count,
        status="uploaded"
    )
    db.add(contract)
    await db.commit()
    await db.refresh(contract)
    
    # Send to background task for heavy processing (using Celery)
    analyze_contract_task.delay(contract.id)
    
    return {"message": "Contract uploaded successfully. Analysis has begun.", "contract_id": contract.id}

@router.get("/status/{contract_id}")
async def get_analysis_status(
    contract_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Check the status of the contract analysis.
    """
    stmt = select(Contract).where(Contract.id == contract_id, Contract.user_id == current_user.id)
    result = await db.execute(stmt)
    contract = result.scalars().first()
    
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
        
    return {"contract_id": contract.id, "status": contract.status}

@router.get("/get-report/{contract_id}")
async def get_report(
    contract_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Retrieves the generated risk report for a contract.
    """
    stmt = select(Contract).where(Contract.id == contract_id, Contract.user_id == current_user.id)
    result = await db.execute(stmt)
    contract = result.scalars().first()
    
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
        
    if contract.status != "complete":
        return {"status": contract.status, "message": "Report is not yet ready."}
        
    # Fetch all clauses and reports for this contract
    reports_stmt = select(RiskReport).where(RiskReport.contract_id == contract_id)
    reports_result = await db.execute(reports_stmt)
    reports = reports_result.scalars().all()
    
    clauses_stmt = select(Clause).where(Clause.contract_id == contract_id)
    clauses_result = await db.execute(clauses_stmt)
    clauses = {c.id: c for c in clauses_result.scalars().all()}
    
    evaluations = []
    for report in reports:
        clause = clauses.get(report.clause_id)
        if clause:
            evaluations.append({
                "heading": clause.heading,
                "clause_type": clause.clause_type,
                "risk_level": report.risk_level,
                "risk_explanation": report.risk_explanation,
                "counter_proposal": report.counter_proposal
            })
            
    markdown_table = generate_markdown_report(evaluations)
    
    return {
        "contract_id": contract.id,
        "filename": contract.filename,
        "status": contract.status,
        "markdown_report": markdown_table,
        "raw_evaluations": evaluations
    }

@router.get("/download-redline/{contract_id}")
async def download_redline(
    contract_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Auto-generates and serves a .docx with redlined high-risk clauses and green fair counter-proposals.
    """
    stmt = select(Contract).where(Contract.id == contract_id, Contract.user_id == current_user.id)
    result = await db.execute(stmt)
    contract = result.scalars().first()
    
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
        
    if contract.status != "complete":
        raise HTTPException(status_code=400, detail="Contract analysis is not complete.")
        
    reports_stmt = select(RiskReport).where(RiskReport.contract_id == contract_id)
    reports_result = await db.execute(reports_stmt)
    reports = reports_result.scalars().all()
    
    clauses_stmt = select(Clause).where(Clause.contract_id == contract_id)
    clauses_result = await db.execute(clauses_stmt)
    clauses = {c.id: c for c in clauses_result.scalars().all()}
    
    report_data = []
    for report in reports:
        clause = clauses.get(report.clause_id)
        if clause:
            report_data.append({
                "heading": clause.heading,
                "content": clause.content,
                "risk_level": report.risk_level,
                "counter_proposal": report.counter_proposal
            })
            
    docx_path = generate_redlined_docx(contract.filename, report_data)
    
    return FileResponse(
        path=docx_path,
        filename=f"redlined_{contract.filename}.docx",
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
