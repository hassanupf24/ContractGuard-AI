import os
from docx import Document
from docx.shared import RGBColor
from docx.enum.text import WD_COLOR_INDEX

def generate_redlined_docx(contract_filename: str, report_data: list[dict], output_dir: str = "downloads") -> str:
    """
    Generates a redlined .docx file where "High-Risk" clauses are struck through
    in red, and the AI's counter-proposals are inserted in green.
    
    report_data expected format:
    [{
      "heading": "...",
      "content": "...",
      "risk_level": "...",
      "counter_proposal": "..."
    }, ...]
    """
    os.makedirs(output_dir, exist_ok=True)
    doc = Document()
    doc.add_heading(f"Redlined Auto-Revision: {contract_filename}", 0)
    
    for item in report_data:
        heading = item.get("heading", "Clause")
        content = item.get("content", "")
        risk_level = item.get("risk_level", "Low")
        counter_proposal = item.get("counter_proposal", "")
        
        doc.add_heading(heading, level=2)
        
        p = doc.add_paragraph()
        
        if risk_level.lower() == "high":
            # Add original text with red strikethrough
            run_orig = p.add_run(content)
            run_orig.font.strike = True
            run_orig.font.color.rgb = RGBColor(255, 0, 0) # Red
            
            p.add_run("\n\n[Counter-Proposal]: ")
            
            # Add counter proposal in green
            run_counter = p.add_run(counter_proposal)
            run_counter.font.color.rgb = RGBColor(0, 128, 0) # Green
            
        elif risk_level.lower() == "medium":
            # Just add original text with yellow highlights 
            # (or orange color) to warn, but don't strike
            run_orig = p.add_run(content)
            run_orig.font.color.rgb = RGBColor(255, 165, 0) # Orange
            
            p.add_run("\n\n[Suggestion]: ")
            run_counter = p.add_run(counter_proposal)
            run_counter.font.color.rgb = RGBColor(0, 0, 255) # Blue
            
        else:
            # Low risk, just normal text
            p.add_run(content)
            
        doc.add_paragraph("_" * 50) # separator
        
    output_path = os.path.join(output_dir, f"redlined_{os.path.basename(contract_filename)}.docx")
    doc.save(output_path)
    return output_path
