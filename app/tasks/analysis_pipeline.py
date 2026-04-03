import os
import json
from celery import Celery
import asyncio

from app.core.config import settings
from app.services.document_parser import parse_to_structured_json
from app.services.clause_extractor import extract_and_classify_clauses
from app.services.risk_analyzer import evaluate_clause_risk
from app.services.vector_store import vector_memory
from app.services.safe_sync import safe_sync
from app.services.localization import localize_and_translate_clause
from app.services.redline_generator import generate_redlined_docx
from app.db.session import AsyncSessionLocal
from app.db.models import Contract, Clause, RiskReport
from sqlalchemy.future import select

# Initialize Celery app
celery_app = Celery(
    "analysis_pipeline",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

async def _process_contract_analysis(contract_id: int):
    """
    Async implementation of the core background task.
    """
    async with AsyncSessionLocal() as db:
        try:
            # 1. Fetch Contract
            stmt = select(Contract).where(Contract.id == contract_id)
            result = await db.execute(stmt)
            contract = result.scalars().first()
            
            if not contract or not contract.raw_text:
                print(f"Contract {contract_id} not found or missing raw text.")
                return
                
            contract.status = "parsing"
            await db.commit()
            
            # 2. Parse Document into Sections
            structured_json = parse_to_structured_json(contract.raw_text)
            contract.structured_json = structured_json
            contract.status = "extracting"
            await db.commit()
            
            # 3. Extract and Classify Clauses
            extracted_data = extract_and_classify_clauses(structured_json)
            
            contract.status = "scoring"
            await db.commit()
            
            # 4. Evaluate Risk & Compare against Vectors
            # Ensure vector memory is loaded (it might need a quick init if running in a new worker)
            if not vector_memory.vector_store:
                vector_memory.initialize()
                
            for clause_data in extracted_data:
                # Save Clause to DB
                new_clause = Clause(
                    contract_id=contract_id,
                    clause_type=clause_data["clause_type"],
                    heading=clause_data["heading"],
                    content=clause_data["content"],
                    classification_confidence=clause_data["confidence"],
                    metadata_tags=clause_data["metadata_tags"],
                    section_index=clause_data["section_index"]
                )
                db.add(new_clause)
                await db.flush() # flush to get clause id
                
                # Safe-Sync check
                sync_check = await safe_sync.check_if_approved(
                    db, contract.user_id, clause_data["clause_type"], clause_data["content"]
                )
                
                # Default risk tracking
                risk_level = "Low"
                risk_explanation = "N/A"
                counter_proposal = "N/A"
                
                # Skip full LLM evaluation if previously approved via SafeSync
                if sync_check["is_previously_approved"]:
                    risk_level = "Low"
                    risk_explanation = f"Safe-Sync: Autmatically approved (Similarity: {sync_check['highest_similarity_score']:.2%})"
                    if "Previously Approved" not in new_clause.metadata_tags:
                        tags = list(new_clause.metadata_tags)
                        tags.append("Previously Approved")
                        new_clause.metadata_tags = tags
                else:
                    # Normal Risk Analysis
                    risk_data = evaluate_clause_risk(clause_data["clause_type"], clause_data["content"])
                    risk_level = risk_data.get("risk_level")
                    risk_explanation = risk_data.get("risk_explanation")
                    counter_proposal = risk_data.get("counter_proposal")
                
                # Optional Legal Localization (Runs only if not Safe-Sync auto-approved)
                arabic_translation = None
                mena_compliance_note = None
                if not sync_check["is_previously_approved"]:
                    localized_data = localize_and_translate_clause(clause_data["clause_type"], clause_data["content"])
                    if localized_data.get("status") == "success":
                        arabic_translation = localized_data.get("arabic_translation")
                        mena_compliance_note = localized_data.get("mena_compliance_note")
                
                # Vector Search Deviation
                deviation = vector_memory.find_deviations(clause_data["clause_type"], clause_data["content"])
                dev_score = deviation.get("deviation_score")
                fair_ref = deviation.get("fair_clause_reference")
                
                # Save Risk Report for Clause
                report = RiskReport(
                    contract_id=contract_id,
                    clause_id=new_clause.id,
                    risk_level=risk_level,
                    risk_explanation=risk_explanation,
                    counter_proposal=counter_proposal,
                    deviation_score=dev_score,
                    fair_clause_reference=fair_ref,
                    arabic_translation=arabic_translation,
                    mena_compliance_note=mena_compliance_note
                )
                db.add(report)
                
            contract.status = "complete"
            await db.commit()
            print(f"Contract {contract_id} analysis complete.")
            
        except Exception as e:
            print(f"Error analyzing contract {contract_id}: {e}")
            if 'contract' in locals() and contract:
                contract.status = "failed"
                try:
                    await db.commit()
                except:
                    pass

@celery_app.task(name="analyze_contract_task")
def analyze_contract_task(contract_id: int):
    """
    Celery task wrapper to run the async pipeline.
    """
    loop = asyncio.get_event_loop()
    if loop.is_closed():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    loop.run_until_complete(_process_contract_analysis(contract_id))
