import json
import numpy as np
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import ApprovedClause
from langchain_openai import OpenAIEmbeddings

def cosine_similarity(vec1: list[float], vec2: list[float]) -> float:
    v1 = np.array(vec1)
    v2 = np.array(vec2)
    return float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))

class SafeSyncMemory:
    def __init__(self):
        self.embeddings = OpenAIEmbeddings()

    async def add_approved_clause(self, db: AsyncSession, user_id: int, category: str, content: str):
        """
        Embeds and stores an approved clause for the user.
        """
        embedding_vector = self.embeddings.embed_query(content)
        new_clause = ApprovedClause(
            user_id=user_id,
            clause_category=category,
            clause_text=content,
            embedding=embedding_vector
        )
        db.add(new_clause)
        await db.commit()
        await db.refresh(new_clause)
        return new_clause

    async def check_if_approved(self, db: AsyncSession, user_id: int, category: str, content: str, threshold: float = 0.90) -> dict:
        """
        Compares the incoming clause to the user's previously approved clauses.
        Returns a dict indicating if a match >= threshold was found.
        """
        content_embedding = self.embeddings.embed_query(content)
        
        # Fetch user's approved clauses (can optimize by category filtering if needed)
        stmt = select(ApprovedClause).where(
            ApprovedClause.user_id == user_id,
            ApprovedClause.clause_category == category
        )
        result = await db.execute(stmt)
        user_clauses = result.scalars().all()
        
        best_match = None
        highest_score = 0.0
        
        for approved in user_clauses:
            if not approved.embedding:
                continue
            score = cosine_similarity(content_embedding, approved.embedding)
            if score > highest_score:
                highest_score = score
                best_match = approved
                
        is_approved = highest_score >= threshold
        
        return {
            "is_previously_approved": is_approved,
            "highest_similarity_score": highest_score,
            "matched_clause_id": best_match.id if (is_approved and best_match is not None) else None
        }

safe_sync = SafeSyncMemory()
