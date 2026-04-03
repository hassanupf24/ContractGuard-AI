import re
import fitz  # PyMuPDF
import json
import pytesseract
from PIL import Image
import io

def ocr_scanned_page(page: fitz.Page) -> str:
    """
    Renders a PyMuPDF page to an image and uses Tesseract OCR to extract text.
    """
    pix = page.get_pixmap(dpi=300)
    img_data = pix.tobytes("png")
    img = Image.open(io.BytesIO(img_data))
    text = pytesseract.image_to_string(img)
    return text

def extract_text_from_pdf(file_path: str) -> tuple[str, int]:
    """
    Extracts text from a PDF. Falls back to OCR if a page contains little to no text.
    Returns the full raw text and the page count.
    """
    full_text = ""
    doc = fitz.open(file_path)
    page_count = len(doc)
    
    for page_num in range(page_count):
        page = doc[page_num]
        text = page.get_text()
        
        # Heuristic: if text length on page is less than 50 chars, it might be a scanned image
        if len(text.strip()) < 50:
            text = ocr_scanned_page(page)
            
        full_text += text + "\n\n"
        
    doc.close()
    return full_text, page_count

def parse_to_structured_json(raw_text: str) -> dict:
    """
    Uses heuristics (regex) to identify section headings and content.
    Returns a structured dictionary preserving document headings/sections.
    """
    # Look for common contract heading patterns
    # Matches: "1. Term", "ARTICLE 1:", "IX. Governing Law", or ALL CAPS lines.
    heading_pattern = re.compile(
        r"^(?:(?:ARTICLE|SECTION)\s+[IVX0-9]+[:\.]?\s*|^\d+[\.\)]\s+|^[A-Z\s,]{5,}:?$)",
        re.MULTILINE
    )
    
    # Split text. The pattern matches the headings.
    # re.split with a capture group returns [pre-text, heading1, content1, heading2, content2...]
    splits = re.split(heading_pattern, raw_text)
    
    # First chunk is any preamble before the first heading
    preamble = splits[0].strip()
    
    sections = []
    
    # If no headings found, return as a single chunk
    if len(splits) == 1:
        sections.append({
            "heading": "General Terms",
            "content": preamble
        })
    else:
        if preamble:
            sections.append({
                "heading": "Preamble/Introduction",
                "content": preamble
            })
            
        # Iterate over headings and content pairs
        for i in range(1, len(splits), 2):
            # heading string was consumed or is in a capture group depending on regex
            # wait, re.split with non-capturing groups drops the separators!
            # Let's fix the regex to capture the heading so it's returned in the list.
            pass

    return {} # Re-write logic correctly

def parse_text_smartly(raw_text: str) -> dict:
    heading_pattern = re.compile(
        r"(^(?:ARTICLE|SECTION)\s+[A-Z0-9]+[:\.]?\s*.*$|^\d+[\.\)]\s+[A-Z].*$|^[A-Z\s]{5,}:?$)",
        re.MULTILINE
    )
    
    lines = raw_text.split('\n')
    sections = []
    current_heading = "General Terms"
    current_content = []
    
    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            continue
            
        if heading_pattern.match(line_clean) and len(line_clean) < 150:
            # Save previous section if exists
            if current_content:
                sections.append({
                    "heading": current_heading,
                    "content": "\n".join(current_content).strip()
                })
            current_heading = line_clean
            current_content = []
        else:
            current_content.append(line_clean)
            
    # Add final section
    if current_content:
        sections.append({
            "heading": current_heading,
            "content": "\n".join(current_content).strip()
        })
        
    return {"title": "Extracted Contract", "sections": sections}
