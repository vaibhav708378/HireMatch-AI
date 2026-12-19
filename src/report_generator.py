"""Generate exportable Markdown/text reports for match analyses."""

from __future__ import annotations

from datetime import datetime, timezone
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
