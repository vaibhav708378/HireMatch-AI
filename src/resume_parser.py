import re
from pathlib import Path
from unicodedata import name

from pypdf import PdfReader
from docx import Document

from src.skill_extractor import extract_skills, get_all_skills

def extract_pdf_text(file_path):
    """
    Extract text from a PDF file.

    Args:
        file_path (str): Path to the PDF file.

    Returns:
        str: Extracted text from the PDF file.
    """
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text()
    return text

def extract_docx_text(file_path):
    """
    Extract text from a DOCX file.

    Args:
        file_path (str): Path to the DOCX file.

    Returns:
        str: Extracted text from the DOCX file.
    """
    doc = Document(file_path)
    text = ""
    for paragraph in doc.paragraphs:
        text += paragraph.text + "\n"
    return text

def extract_email(text):
    """
    Extract email addresses from the given text.

    Args:
        text (str): Input text.

    Returns:
        list: List of extracted email addresses.
    """
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.findall(email_pattern, text)

def extract_candidate_name(text):
    """
    Extract candidate name from the given text.

    Args:
        text (str): Input text.

    Returns:
        str: Extracted candidate name.
    """
    lines = text.split('\n')
    for line in lines:
        if line.strip() and not line.strip().startswith('Email:') and not line.strip().startswith('Phone:'):
            return line.strip()
    return "Not detected"

def parse_resume(file_path):
    """
    Parse a resume file (PDF or DOCX) and extract candidate information. """
    
    file_extension = Path(file_path).suffix.lower()
    if file_extension == '.pdf':
        text = extract_pdf_text(file_path)
    elif file_extension == '.docx':
        text = extract_docx_text(file_path)
    else:
        raise ValueError("Unsupported file format. Please provide a PDF or DOCX file.")

    candidate = {
    "name": extract_candidate_name(text),
    "email": extract_email(text),
    "phone": re.findall(r'\+?\d[\d -]{8,}\d', text),
    "skills": get_all_skills(text),
    "categorized_skills": extract_skills(text),
    "resume_text": text
}

    return candidate