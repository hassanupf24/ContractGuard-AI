import os
import json
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.schema import Document

class StandardFairClausesVectorStore:
    def __init__(self, data_path: str = "app/data/fair_clauses.json"):
        self.data_path = data_path
        self.embeddings = OpenAIEmbeddings()
        self.vector_store = None

    def initialize(self):
        """
        Loads the fair clauses from JSON and builds the FAISS index.
        """
        if not os.path.exists(self.data_path):
            print(f"Warning: Fair clauses data not found at {self.data_path}")
            return
            
        with open(self.data_path, "r") as f:
            data = json.load(f)
            
        docs = []
        for item in data:
            doc = Document(
                page_content=item["clause_text"],
                metadata={"category": item["category"]}
            )
            docs.append(doc)
            
        self.vector_store = FAISS.from_documents(docs, self.embeddings)
        print(f"FAISS Vector Store initialized with {len(docs)} standard fair clauses.")

    def find_deviations(self, clause_type: str, user_clause_text: str) -> dict:
        """
        Compares a user's clause against the standard fair clauses in the FAISS index.
        Returns the closest fair clause and a distance score (deviation).
        """
        if not self.vector_store:
            return {"status": "FAISS not initialized"}
            
        # We can filter by category to ensure apples-to-apples comparison
        # FAISS allows filtering via metadata, though the exact syntax depends on the LangChain version.
        # Alternatively, we can search the whole index and post-filter or just rely on semantic similarity.
        try:
            # We use similarity_search_with_distance (L2 distance usually for FAISS)
            results = self.vector_store.similarity_search_with_score(
                user_clause_text,
                k=3
            )
            
            # Filter results for the same category, or take the absolute closest if category is missing/wrong.
            best_match = None
            min_distance = float('inf')
            
            for doc, distance in results:
                if doc.metadata.get("category") == clause_type or best_match is None:
                    if distance < min_distance:
                        best_match = doc
                        min_distance = distance
                        
            if not best_match:
                return {"status": "No matching standard clause found."}
                
            return {
                "deviation_score": float(min_distance), # Higher distance means larger deviation
                "fair_clause_reference": best_match.page_content,
                "fair_clause_category": best_match.metadata.get("category")
            }
            
        except Exception as e:
            print(f"Error during FAISS similarity search: {e}")
            return {"status": "Error during search"}

# Singleton instance
vector_memory = StandardFairClausesVectorStore()
