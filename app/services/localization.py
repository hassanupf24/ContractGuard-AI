import os
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.output_parsers import PydanticOutputParser

class BilingualRiskSummary(BaseModel):
    english_summary: str = Field(description="Summary of the potential conflict or risk in English.")
    arabic_translation: str = Field(description="Formal Arabic legal translation of the clause, avoiding literal translation.")
    mena_compliance_note: str = Field(description="Cross-reference notes emphasizing compatibilities or conflicts with the Civil Transactions Act and local MENA trade regulations (in English).")
    arabic_mena_compliance_note: str = Field(description="The formal Arabic translation of the MENA compliance note.")

def localize_and_translate_clause(clause_type: str, content: str) -> dict:
    """
    Translates complex English legal clauses to formal Arabic and 
    evaluates them against MENA region commercial law frameworks.
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0.1)
    parser = PydanticOutputParser(pydantic_object=BilingualRiskSummary)
    
    prompt = PromptTemplate(
        template="""You are an expert bilingual Corporate Attorney specializing in MENA regional commercial law.
Your task is to localize an English contract clause into Arabic and cross-reference it against MENA frameworks.

Clause Category: {clause_type}
Clause Content: {content}

Instructions:
1. Translate the 'Clause Content' into formal, proper Arabic legal terminology (avoiding literal/machine-like translation).
2. Summarize the risk of this clause in English.
3. Cross-reference the obligations in this clause with standard MENA region commercial law frameworks (specifically the Civil Transactions Act and local trade regulations). Note any conflicts or compatibilities.
4. Provide the formal Arabic translation of this cross-reference compliance note.

{format_instructions}""",
        input_variables=["clause_type", "content"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )
    
    chain = prompt | llm | parser
    
    try:
        output: BilingualRiskSummary = chain.invoke({"clause_type": clause_type, "content": content})
        return {
            "english_summary": output.english_summary,
            "arabic_translation": output.arabic_translation,
            "mena_compliance_note": output.mena_compliance_note,
            "arabic_mena_compliance_note": output.arabic_mena_compliance_note,
            "status": "success"
        }
    except Exception as e:
        print(f"Localization failed: {e}")
        return {
            "status": "error",
            "error_msg": str(e)
        }
