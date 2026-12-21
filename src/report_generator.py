"""Generate exportable Markdown/text reports for match analyses."""

from __future__ import annotations

from datetime import datetime, timezone
import re
import textwrap
from typing import Any


def generate_match_report_markdown(
    analysis: dict[str, Any],
    resume_name: str = "Resume",
    job_title: str = "Job Role",
    company: str = "",
) -> str:
    """Create a structured Markdown report summarizing a match analysis."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    matched = analysis.get("matched_skills", [])
    missing = analysis.get("missing_skills", [])
    related = analysis.get("related_skills", [])
    weights = analysis.get("weights_used", {})

    lines = [
        "# HireMatch-AI — Compatibility Analysis Report",
        "",
        f"**Generated:** {timestamp}",
        f"**Resume:** {resume_name}",
        f"**Target Role:** {job_title}" + (f" ({company})" if company and company != "Not specified" else ""),
        "",
        "## Score Summary",
        "",
        f"- **Overall Match Score:** {analysis.get('overall_match_score', 0)}% ({analysis.get('alignment_band', '')})",
        f"- **Skill Match Coverage:** {analysis.get('skill_match_percentage', 0)}% (Weight: {weights.get('skills', 40)}%)",
        f"- **Semantic Similarity:** {analysis.get('semantic_similarity_score', 0)}% (Weight: {weights.get('semantic', 30)}%)",
        f"- **Experience Alignment:** {analysis.get('experience_alignment_score', 0)}% (Weight: {weights.get('experience', 20)}%)",
        f"- **Education Alignment:** {analysis.get('education_alignment_score', 0)}% (Weight: {weights.get('education', 10)}%)",
        "",
        f"**Calculation:** `{analysis.get('calculation_formula', '')}`",
        "",
        "## Matched Skills",
        "",
        ", ".join(matched) if matched else "_None detected._",
        "",
        "## Missing Required Skills",
        "",
        ", ".join(missing) if missing else "_No missing required skills detected._",
        "",
        "## Related / Transferable Skills",
        "",
    ]

    if related:
        for item in related:
            lines.append(
                f"- **{item.get('missing_skill')}** — transferable: "
                f"{', '.join(item.get('related_candidate_skills', []))}"
            )
    else:
        lines.append("_None identified._")

    lines.extend(
        [
            "",
            "## Disclaimer",
            "",
            analysis.get(
                "disclaimer",
                "This report is automated decision support and not a guarantee of hiring suitability.",
            ),
        ]
    )

    return "\n".join(lines)


def generate_match_report_pdf(markdown: str) -> bytes:
    """Render a small dependency-free, paginated PDF from the match report."""
    plain_lines: list[str] = []
    for raw_line in markdown.splitlines():
        line = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", raw_line)
        line = re.sub(r"[*_`#]", "", line).strip()
        if not line:
            plain_lines.append("")
            continue
        wrapped = textwrap.wrap(line, width=92, subsequent_indent="  ") or [""]
        plain_lines.extend(wrapped)

    # Helvetica is a built-in PDF font; replace unsupported glyphs to keep files valid.
    normalized = [line.encode("ascii", errors="replace").decode("ascii") for line in plain_lines]
    page_lines = 48
    chunks = [normalized[index:index + page_lines] for index in range(0, len(normalized), page_lines)] or [[]]
    objects: list[bytes] = []
    page_ids = [4 + index * 2 for index in range(len(chunks))]
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append((f"<< /Type /Pages /Kids [{' '.join(f'{page_id} 0 R' for page_id in page_ids)}] /Count {len(page_ids)} >>").encode("ascii"))
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    for index, lines in enumerate(chunks):
        page_id = page_ids[index]
        content_id = page_id + 1
        commands = ["BT", "/F1 10 Tf", "52 744 Td", "14 TL"]
        for line in lines:
            safe_line = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            commands.extend((f"({safe_line}) Tj", "T*"))
        commands.append("ET")
        stream = "\n".join(commands).encode("ascii")
        objects.append((f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>").encode("ascii"))
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream")

    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode("ascii"))
        output.extend(obj)
        output.extend(b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii"))
    return bytes(output)
