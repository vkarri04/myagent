"""Resume parser module - extracts structured data from PDF, DOCX, and TXT resumes."""

import os
import re

import pdfplumber
from docx import Document


def parse_resume(file_path: str) -> dict:
    """Parse a resume file and return structured data.

    Args:
        file_path: Path to the resume file (PDF, DOCX, or TXT).

    Returns:
        Dictionary with extracted resume fields.
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        text = _extract_text_from_pdf(file_path)
    elif ext == ".docx":
        text = _extract_text_from_docx(file_path)
    elif ext == ".txt":
        text = _extract_text_from_txt(file_path)
    else:
        raise ValueError(f"Unsupported file format: {ext}. Use .pdf, .docx, or .txt")

    return _extract_fields(text)


def _extract_text_from_pdf(file_path: str) -> str:
    text_parts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def _extract_text_from_docx(file_path: str) -> str:
    doc = Document(file_path)
    return "\n".join(para.text for para in doc.paragraphs if para.text.strip())


def _extract_text_from_txt(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def _extract_fields(text: str) -> dict:
    """Extract structured fields from raw resume text."""
    return {
        "raw_text": text,
        "name": _extract_name(text),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
        "skills": _extract_skills(text),
        "experience": _extract_experience(text),
        "education": _extract_education(text),
    }


def _extract_name(text: str) -> str:
    """Extract candidate name (assumes it's the first non-empty line)."""
    for line in text.split("\n"):
        line = line.strip()
        if line and not re.search(r"[@\d]", line) and len(line) < 60:
            return line
    return ""


def _extract_email(text: str) -> str:
    match = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
    return match.group(0) if match else ""


def _extract_phone(text: str) -> str:
    match = re.search(
        r"(\+?1?\s*[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})", text
    )
    return match.group(0).strip() if match else ""


def _extract_skills(text: str) -> list[str]:
    """Extract skills from a skills section or common keywords."""
    skills = []
    # Try to find a skills section
    skills_match = re.search(
        r"(?:skills|technical skills|core competencies|technologies)[:\s]*\n?(.*?)(?:\n\s*\n|\Z)",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    if skills_match:
        skills_text = skills_match.group(1)
        # Split by common delimiters
        raw = re.split(r"[,|•·\n\t]+", skills_text)
        skills = [s.strip(" -–") for s in raw if s.strip(" -–")]

    # Deduplicate and filter short/empty entries
    seen = set()
    result = []
    for skill in skills:
        lower = skill.lower()
        if lower and lower not in seen and len(skill) > 1:
            seen.add(lower)
            result.append(skill)
    return result


def _extract_experience(text: str) -> str:
    """Extract the experience section as raw text."""
    match = re.search(
        r"(?:experience|work history|employment)[:\s]*\n(.*?)(?=\n\s*(?:education|skills|projects|certifications|references|\Z))",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    return match.group(1).strip() if match else ""


def _extract_education(text: str) -> str:
    """Extract the education section as raw text."""
    match = re.search(
        r"(?:education|academic)[:\s]*\n(.*?)(?=\n\s*(?:experience|skills|projects|certifications|references|\Z))",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    return match.group(1).strip() if match else ""
