import os
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.output_parsers import PydanticOutputParser

class RiskEvaluation(BaseModel):
    risk_level: str = Field(description="Must be exactly one of: 'Low', 'Medium', 'High'")
    risk_explanation: str = Field(description="Plain English explanation of why it is a risk, without legalese.")
    counter_proposal: str = Field(description="A fair, mutually beneficial counter-proposal that the user can suggest.")
    
def evaluate_clause_risk(clause_type: str, content: str) -> dict:
    """
    Acts as a Senior Corporate Lawyer to evaluate the risk of a single contract clause.
    Returns the risk level, explanation, and a counter-proposal.
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0.2)
    parser = PydanticOutputParser(pydantic_object=RiskEvaluation)
    
    prompt = PromptTemplate(
        template="""You are a Senior Corporate Lawyer analyzing a contract on behalf of your client. 
Your goal is to protect your client from hidden traps, unfair obligations, and excessive liabilities.

Clause Category: {clause_type}
Clause Content: {content}

Based on standard business practices:
1. Evaluate the risk level (Low, Medium, High).
2. Explain 'Why it's a risk' in simple, non-legal English.
3. Suggest a 'Fair Counter-Proposal' that provides a balanced, realistic alternative for negotiations.

{format_instructions}""",
        input_variables=["clause_type", "content"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )
    
    chain = prompt | llm | parser
    
    try:
        output: RiskEvaluation = chain.invoke({"clause_type": clause_type, "content": content})
        return {
            "risk_level": output.risk_level,
            "risk_explanation": output.risk_explanation,
            "counter_proposal": output.counter_proposal
        }
    except Exception as e:
        print(f"Error evaluating risk for clause: {e}")
        return {
            "risk_level": "Unknown",
            "risk_explanation": "Failed to analyze risk.",
            "counter_proposal": "N/A"
        }

def generate_markdown_report(evaluations: list[dict]) -> str:
    """
    Takes a list of evaluated clauses and formats them into a clean Markdown table.
    """
    md = "## Contract Risk Report\n\n"
    md += "| Heading | Category | Risk Level | Why it's a risk | Counter-Proposal |\n"
    md += "|---------|----------|------------|-----------------|------------------|\n"
    
    for ev in evaluations:
        heading = ev.get("heading", "N/A").replace("|", "\\|")
        ctype = ev.get("clause_type", "N/A").replace("|", "\\|")
        level = ev.get("risk_level", "N/A")
        
        # Add visual indicators for risk level
        if level == "High":
            level = "🔴 High"
        elif level == "Medium":
            level = "🟡 Medium"
        elif level == "Low":
            level = "🟢 Low"
            
        why = ev.get("risk_explanation", "").replace("\n", " ").replace("|", "\\|")
        counter = ev.get("counter_proposal", "").replace("\n", " ").replace("|", "\\|")
        
        md += f"| {heading} | {ctype} | {level} | {why} | {counter} |\n"
        
    return md
