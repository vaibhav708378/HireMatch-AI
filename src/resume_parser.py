"""Resume text extraction and structured NLP parsing for PDF, DOCX, and TXT.

Preserves backwards-compatible keys (`name`, `email`, `phone`, `skills`,
`categorized_skills`, `resume_text`) while adding structured extraction for
education, work experience, internships, projects, certifications, links,
summary, frameworks, databases, and quality diagnostics.

Never fabricates missing fields — unavailable fields return empty lists,
None, or 'Not detected'.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from docx import Document
from pypdf import PdfReader

from src.skill_extractor import extract_skills_detailed, get_display_name
from src.text_preprocessing import clean_raw_text, extract_resume_entities, get_nlp

SECTION_HEADERS: dict[str, list[str]] = {
    "summary": [
        "summary", "professional summary", "career objective", "objective",
        "profile", "about me", "executive summary",
    ],
    "skills": [
        "skills", "technical skills", "core skills", "key skills",
        "technologies", "tech stack", "competencies", "skills & tools",
    ],
    "education": [
        "education", "academic background", "academics", "qualifications",
        "educational qualifications",
    ],
    "experience": [
        "experience", "work experience", "professional experience",
        "employment", "employment history", "career history",
    ],
    "internships": [
        "internships", "internship", "internship experience", "training",
    ],
    "projects": [
        "projects", "academic projects", "personal projects", "key projects",
        "selected projects", "project experience",
    ],
    "certifications": [
        "certifications", "certification", "licenses", "licenses & certifications",
        "certificates", "courses & certifications", "credentials",
    ],
    "achievements": [
        "achievements", "awards", "honors", "accomplishments",
    ],
}

ALL_KNOWN_HEADERS = {
    alias: canonical
    for canonical, aliases in SECTION_HEADERS.items()
    for alias in aliases
}

DEGREE_PATTERNS = [
    r"\b(ph\.?d\.?|doctorate|doctor of philosophy)\b",
    r"\b(m\.?tech\.?|m\.?e\.?|m\.?s\.?|m\.?sc\.?|m\.?c\.?a\.?|mba|master(?:'s)?(?:\s+of\s+[a-z ]+)?)\b",
    r"\b(b\.?tech\.?|b\.?e\.?|b\.?s\.?|b\.?sc\.?|b\.?c\.?a\.?|bba|bachelor(?:'s)?(?:\s+of\s+[a-z ]+)?)\b",
    r"\b(associate(?:'s)?(?:\s+degree)?|diploma|higher secondary|hsc|ssc|12th|10th)\b",
]

NON_NAME_WORDS = {
    "resume", "curriculum", "vitae", "cv", "profile", "summary", "objective",
    "email", "phone", "mobile", "contact", "address", "linkedin", "github",
    "portfolio", "page", "skills", "education", "experience", "projects",
}


class ResumeExtractionError(ValueError):
    """Raised when a resume file cannot be parsed or contains no extractable text."""


def extract_pdf_text(
    file_path: str | Path,
    enable_ocr: bool = False,
    ocr_language: str = "en",
    ocr_max_pages: int = 5,
) -> str:
    """Extract text safely from all pages of a PDF file."""
    try:
        import fitz  # PyMuPDF

        with fitz.open(str(file_path)) as doc:
            fitz_text = clean_raw_text("\n\n".join(page.get_text("text") for page in doc))
        if fitz_text:
            return fitz_text
    except ImportError:
        pass
    except Exception:
        # pypdf below gives a consistent error for corrupt and encrypted files.
        pass

    try:
        reader = PdfReader(str(file_path))
    except Exception as exc:
        raise ResumeExtractionError(
            "Unable to read PDF file. The file may be corrupted or encrypted."
        ) from exc

    if getattr(reader, "is_encrypted", False):
        raise ResumeExtractionError(
            "Password-protected PDF files are not supported. Please upload an unlocked PDF."
        )

    chunks: list[str] = []
    for page in reader.pages:
        try:
            page_text = page.extract_text() or ""
        except Exception:
            page_text = ""
        if page_text.strip():
            chunks.append(page_text.strip())

    extracted = clean_raw_text("\n\n".join(chunks))
    if extracted or not enable_ocr:
        return extracted

    # OCR runs only after both normal PDF text extractors found no selectable text.
    from src.ocr_service import extract_scanned_pdf_text

    return clean_raw_text(
        extract_scanned_pdf_text(file_path, language=ocr_language, max_pages=ocr_max_pages)
    )


def extract_docx_text(file_path: str | Path) -> str:
    """Extract text from DOCX paragraphs, tables, headers, and footers."""
    try:
        doc = Document(str(file_path))
    except Exception as exc:
        raise ResumeExtractionError(
            "Unable to read DOCX file. The file may be corrupted or invalid."
        ) from exc

    lines: list[str] = []

    # Headers (some templates put candidate name/contact here)
    for section in doc.sections:
        for para in section.header.paragraphs:
            if para.text.strip():
                lines.append(para.text.strip())

    # Main body paragraphs
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            lines.append(paragraph.text.strip())

    # Tables (common for two-column resumes and skills matrices)
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                # Deduplicate adjacent merged-cell text
                deduped = [cells[0]]
                for val in cells[1:]:
                    if val != deduped[-1]:
                        deduped.append(val)
                lines.append(" | ".join(deduped))

    # Footers
    for section in doc.sections:
        for para in section.footer.paragraphs:
            if para.text.strip():
                lines.append(para.text.strip())

    return clean_raw_text("\n".join(lines))


def extract_txt_text(file_path: str | Path) -> str:
    """Extract text from a plain-text TXT resume using UTF-8 with fallback decoding."""
    raw = Path(file_path).read_bytes()
    if b"\x00" in raw[:1024]:
        raise ResumeExtractionError("Invalid TXT file containing binary data.")
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return clean_raw_text(raw.decode(encoding))
        except UnicodeDecodeError:
            continue
    raise ResumeExtractionError("Unable to decode TXT resume text encoding.")


def extract_text_from_file(file_path: str | Path) -> str:
    """Dispatch text extraction based on file extension (.pdf, .docx, .txt)."""
    ext = Path(file_path).suffix.lower()
    if ext == ".pdf":
        return extract_pdf_text(file_path)
    if ext == ".docx":
        return extract_docx_text(file_path)
    if ext == ".txt":
        return extract_txt_text(file_path)
    raise ValueError(
        "Unsupported file format. Please upload a PDF, DOCX, or TXT file."
    )


def extract_email(text: str) -> list[str]:
    """Extract deduplicated email addresses from text."""
    pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    found = re.findall(pattern, text)
    seen: set[str] = set()
    result: list[str] = []
    for email in found:
        low = email.lower()
        if low not in seen:
            seen.add(low)
            result.append(email)
    return result


def extract_phone_numbers(text: str) -> list[str]:
    """Extract likely phone numbers while rejecting year ranges like '2024 - 2028'."""
    pattern = re.compile(r"(?<!\d)(\+?\d{1,3}[\s.-]?)?(?:\(\d{2,5}\)|\d{2,5})[\s.-]?\d{3,5}[\s.-]?\d{3,5}(?!\d)")
    results: list[str] = []
    seen: set[str] = set()
    for match in pattern.finditer(text):
        raw = match.group(0).strip()
        digits = re.sub(r"\D", "", raw)
        # Reject pure 8-digit year ranges like 2024-2028 or 2020-2024
        if re.fullmatch(r"(19|20)\d{2}\s*[-–—]\s*(19|20)\d{2}", raw):
            continue
        if 10 <= len(digits) <= 15 and digits not in seen:
            seen.add(digits)
            results.append(raw)
    return results


def extract_links(text: str) -> list[str]:
    """Extract GitHub, LinkedIn, and portfolio URLs."""
    pattern = re.compile(
        r"(?:https?://[^\s,;|)]+|(?:www\.)?(?:linkedin\.com|github\.com)/[^\s,;|)]+)",
        re.IGNORECASE,
    )
    seen: set[str] = set()
    links: list[str] = []
    for match in pattern.findall(text):
        cleaned = match.rstrip(".,;:")
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            links.append(cleaned)
    return links


def extract_candidate_name(text: str) -> str:
    """Extract candidate name using header heuristics with spaCy PERSON fallback."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    for line in lines[:8]:
        candidate = re.sub(r"\s*\|.*$", "", line).strip()
        if not candidate or len(candidate) > 50 or len(candidate) < 2:
            continue
        if "@" in candidate or "http" in candidate.lower() or "www." in candidate.lower():
            continue
        if re.search(r"\d{3,}", candidate):
            continue
        low = candidate.lower().strip(":")
        if low in ALL_KNOWN_HEADERS:
            continue
        words = re.findall(r"[A-Za-z][A-Za-z.'-]*", candidate)
        if not (1 <= len(words) <= 4):
            continue
        if any(w.lower().strip(".") in NON_NAME_WORDS for w in words):
            continue
        # Avoid lines that look like role statements or sentences with commas
        if "," in candidate and len(words) > 3:
            continue
        return candidate

    # Fallback: spaCy PERSON entity in top 350 characters
    nlp = get_nlp()
    if nlp is not None:
        doc = nlp(text[:400])
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                val = ent.text.strip().splitlines()[0].strip()
                words = val.split()
                if 1 <= len(words) <= 4 and not any(w.lower() in NON_NAME_WORDS for w in words):
                    return val

    return "Not detected"


def split_sections(text: str) -> dict[str, str]:
    """Segment resume text into canonical sections based on heading lines."""
    sections: dict[str, list[str]] = {}
    current_section: str | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if current_section is not None:
                sections.setdefault(current_section, []).append("")
            continue

        normalized = re.sub(r"[:\-–—_=*#•]+$", "", line).strip()
        normalized = re.sub(r"^[\d.\s•\-*#]+", "", normalized).strip().lower()

        if len(normalized) <= 40 and normalized in ALL_KNOWN_HEADERS:
            current_section = ALL_KNOWN_HEADERS[normalized]
            sections.setdefault(current_section, [])
            continue

        if current_section is not None:
            sections[current_section].append(line)

    return {
        name: clean_raw_text("\n".join(content))
        for name, content in sections.items()
        if "\n".join(content).strip()
    }


def _split_entries(section_text: str) -> list[str]:
    """Split a resume section into clean readable items or blocks."""
    if not section_text or not section_text.strip():
        return []
    blocks = [b.strip() for b in re.split(r"\n{2,}", section_text) if b.strip()]
    if len(blocks) > 1:
        return [re.sub(r"\s*\n\s*", " | ", b) for b in blocks]

    items: list[str] = []
    for line in section_text.splitlines():
        cleaned = re.sub(r"^[\s\-*•▪●◦]+", "", line).strip()
        if cleaned:
            items.append(cleaned)
    return items


def parse_education_entries(section_text: str, full_text: str) -> list[dict[str, Any]]:
    """Extract structured education entries without fabricating missing details."""
    source = section_text or ""
    if not source:
        # Check if full text explicitly contains degree mentions (e.g., unstructured resume)
        found_lines = [
            ln.strip()
            for ln in full_text.splitlines()
            if any(re.search(pat, ln, re.IGNORECASE) for pat in DEGREE_PATTERNS)
        ]
        source = "\n".join(found_lines)

    if not source.strip():
        return []

    raw_items = _split_entries(source)
    entries: list[dict[str, Any]] = []
    # Keep grouped block if a single block has degree + institution on subsequent lines
    if len(raw_items) == 2 and not any(
        re.search(p, raw_items[1], re.IGNORECASE) for p in DEGREE_PATTERNS
    ):
        raw_items = [" | ".join(raw_items)]

    for item in raw_items:
        degree = None
        for pat in DEGREE_PATTERNS:
            m = re.search(pat, item, re.IGNORECASE)
            if m:
                degree = m.group(0).strip()
                break
        years = re.findall(r"(?:19|20)\d{2}(?:\s*[-–—]\s*(?:(?:19|20)\d{2}|present|current))?", item, re.IGNORECASE)
        entries.append(
            {
                "raw": item,
                "degree": degree,
                "timeline": years[0] if years else None,
            }
        )
    return entries


def extract_years_of_experience(text: str, experience_section: str) -> dict[str, Any]:
    """Detect stated years of experience honestly without fabricating numbers."""
    combined = experience_section or ""
    is_fresher = bool(
        re.search(r"\b(fresher|entry[- ]level|no prior experience|seeking first)\b", combined or text, re.IGNORECASE)
    )

    explicit_matches = re.findall(
        r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience",
        text,
        re.IGNORECASE,
    )
    if explicit_matches:
        years = max(float(m) for m in explicit_matches)
        return {
            "stated_years": round(years, 1),
            "is_fresher": False,
            "source": "explicit_mention",
        }

    # Estimate from date ranges strictly inside experience/internships sections
    if combined:
        ranges = re.findall(
            r"((?:19|20)\d{2})\s*[-–—to]+\s*((?:19|20)\d{2}|present|current)",
            combined,
            re.IGNORECASE,
        )
        if ranges:
            from datetime import datetime

            current_year = datetime.now().year
            total = 0.0
            for start_s, end_s in ranges:
                start_y = int(start_s)
                end_y = current_year if end_s.lower() in {"present", "current"} else int(end_s)
                if 1970 <= start_y <= end_y <= current_year + 1:
                    total += max(0.5, float(end_y - start_y))
            if total > 0:
                return {
                    "stated_years": round(min(total, 40.0), 1),
                    "is_fresher": False,
                    "source": "experience_date_ranges",
                }

    if is_fresher:
        return {
            "stated_years": 0.0,
            "is_fresher": True,
            "source": "explicit_fresher",
        }

    return {
        "stated_years": None,
        "is_fresher": False,
        "source": "not_detected",
    }


def parse_resume_text(text: str, filename: str | None = None) -> dict[str, Any]:
    """Parse raw extracted resume text into a structured candidate record."""
    cleaned = clean_raw_text(text)
    if not cleaned:
        raise ResumeExtractionError(
            "No readable text could be extracted from the resume. "
            "If this is a scanned PDF image, please upload a text-based PDF, DOCX, or TXT file."
        )

    warnings: list[str] = []
    if len(cleaned.split()) < 15:
        warnings.append("Very little text was extracted. Please verify your file is not scanned or truncated.")

    emails = extract_email(cleaned)
    phones = extract_phone_numbers(cleaned)
    links = extract_links(cleaned)
    candidate_name = extract_candidate_name(cleaned)
    entities = extract_resume_entities(cleaned)
    nlp = get_nlp()
    nlp_model_version = (
        f"{nlp.meta.get('name', 'en_core_web_sm')}:{nlp.meta.get('version', 'unknown')}"
        if nlp is not None
        else None
    )

    skill_info = extract_skills_detailed(cleaned)
    cat_disp = skill_info["categorized_display"]
    sections = split_sections(cleaned)

    summary_text = sections.get("summary")
    education_entries = parse_education_entries(sections.get("education", ""), cleaned)
    experience_entries = _split_entries(sections.get("experience", ""))
    internship_entries = _split_entries(sections.get("internships", ""))
    project_entries = _split_entries(sections.get("projects", ""))
    certification_entries = _split_entries(sections.get("certifications", ""))
    achievement_entries = _split_entries(sections.get("achievements", ""))

    # Combine experience + internship text when checking explicit dates only if experience has none
    exp_text_for_years = sections.get("experience", "")
    exp_summary = extract_years_of_experience(cleaned, exp_text_for_years)

    if candidate_name == "Not detected":
        warnings.append("Candidate full name was not detected automatically.")
    if not emails:
        warnings.append("Email address was not detected.")
    if not skill_info["skills"]:
        warnings.append("No recognized technical skills were detected.")

    return {
        # Legacy-compatible keys
        "name": candidate_name,
        "email": emails,
        "phone": phones,
        "skills": skill_info["skills"],
        "categorized_skills": skill_info["categorized_skills"],
        "resume_text": cleaned,
        # Rich structured fields required by HireMatch-AI
        "filename": filename,
        "full_name": candidate_name if candidate_name != "Not detected" else None,
        "primary_email": emails[0] if emails else None,
        "primary_phone": phones[0] if phones else None,
        "links": links,
        "summary": summary_text,
        "technical_skills": skill_info["display_skills"],
        "skill_details": skill_info["details"],
        "categorized_display_skills": cat_disp,
        "recruitment_skill_categories": skill_info.get("recruitment_categories", {}),
        "programming_languages": cat_disp.get("Programming Languages", []),
        "frameworks_and_libraries": skill_info["frameworks_and_libraries"],
        "web_development": cat_disp.get("Web Development", []),
        "data_science": cat_disp.get("Data Science", []),
        "ai_and_nlp": cat_disp.get("AI and NLP", []),
        "databases": cat_disp.get("Databases", []),
        "cloud_and_tools": cat_disp.get("Cloud and Tools", []),
        "education": education_entries,
        "work_experience": experience_entries,
        "experience_info": exp_summary,
        "entities": entities,
        "model_versions": {"spacy": nlp_model_version},
        "internships": internship_entries,
        "projects": project_entries,
        "certifications": certification_entries,
        "achievements": achievement_entries,
        "sections_detected": sorted(sections.keys()),
        "word_count": len(cleaned.split()),
        "extraction_warnings": warnings,
        "detection_note": (
            "Extracted strictly from resume text using NLP and rule-based parsing. "
            "Fields marked 'Not detected' were absent or unclear in the document. "
            "Mentioning a skill does not verify professional proficiency."
        ),
    }


def parse_resume(file_path: str | Path) -> dict[str, Any]:
    """Parse a resume file (PDF, DOCX, or TXT) and extract candidate information."""
    path = Path(file_path)
    if path.suffix.lower() == ".pdf":
        from app.config import get_settings

        settings = get_settings()
        text = extract_pdf_text(
            path,
            enable_ocr=settings.enable_ocr,
            ocr_language=settings.ocr_language,
            ocr_max_pages=settings.ocr_max_pages,
        )
    else:
        text = extract_text_from_file(path)
    return parse_resume_text(text, filename=path.name)


def format_skill_label(skill: str) -> str:
    return get_display_name(skill)
