import os
from typing import List
from pydantic import BaseModel, Field
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_experimental.text_splitter import SemanticChunker
from langchain.prompts import PromptTemplate
from langchain.output_parsers import PydanticOutputParser
import json

class ClassifiedClause(BaseModel):
    clause_type: str = Field(description="The legal category of the clause, e.g., Indemnification, Force Majeure, IP, Termination, etc.")
    heading: str = Field(description="The inferred or original heading of this clause.")
    content: str = Field(description="The actual text content of the clause.")
    metadata_tags: List[str] = Field(description="3-5 descriptive tags for querying.")
    confidence: float = Field(description="Confidence score (0.0 - 1.0) of the classification.")

class ExtractedClauses(BaseModel):
    clauses: List[ClassifiedClause]

def extract_and_classify_clauses(structured_json: dict) -> List[dict]:
    """
    Takes the structured JSON from the parser, splits into semantic chunks if needed,
    and classifies each chunk into a legal category using GPT-4o.
    """
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        raise ValueError("OPENAI_API_KEY must be set.")

    # Using GPT-4o for classification
    llm = ChatOpenAI(model="gpt-4o", temperature=0.0)
    
    parser = PydanticOutputParser(pydantic_object=ClassifiedClause)
    
    prompt = PromptTemplate(
        template="You are an expert corporate lawyer. Classify the following contract section into a standard legal category.\n"
                 "Available categories: Indemnification, Force Majeure, Intellectual Property, Termination, Confidentiality, Liability, Payment Terms, Governing Law, Dispute Resolution, Non-Compete, Warranty, General/Other.\n\n"
                 "{format_instructions}\n\nSection Heading: {heading}\nSection Content: {content}\n",
        input_variables=["heading", "content"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )
    
    chain = prompt | llm | parser
    
    results = []
    
    # Process each section identified by the parser
    # If a section is very long, we could use SemanticChunker here, but for now we rely
    # on the parser's sectioning. We can refine sections if needed.
    for i, section in enumerate(structured_json.get("sections", [])):
        heading = section.get("heading", "Unknown")
        content = section.get("content", "")
        
        if len(content) < 50:
            # Skip very short or empty sections
            continue
            
        try:
            output: ClassifiedClause = chain.invoke({"heading": heading, "content": content})
            results.append({
                "clause_type": output.clause_type,
                "heading": output.heading,
                "content": output.content,
                "confidence": output.confidence,
                "metadata_tags": output.metadata_tags,
                "section_index": i
            })
        except Exception as e:
            print(f"Failed to classify section {heading}: {e}")
            results.append({
                "clause_type": "General/Other",
                "heading": heading,
                "content": content,
                "confidence": 0.0,
                "metadata_tags": ["error", "unclassified"],
                "section_index": i
            })
            
    return results

def chunk_with_semantic_splitter(text: str) -> List[str]:
    """
    Optional util: Use LangChain's SemanticChunker if text doesn't have clear headings.
    """
    embeddings = OpenAIEmbeddings()
    text_splitter = SemanticChunker(embeddings)
    docs = text_splitter.create_documents([text])
    return [doc.page_content for doc in docs]
