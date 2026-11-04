
from src.resume_parser import parse_resume

import json

resume_path = "data/sample_resumes/sample_resume.docx"

try:
    result = parse_resume(resume_path)

    print("\n========== HIREMATCH AI ==========")

    print("\nCandidate Name:")
    print(result["name"])

    print("\nEmail:")
    print(result["email"])

    print("\nPhone:")
    print(result["phone"])

    print("\nExtracted Skills:")
    print(json.dumps(
        result["categorized_skills"],
        indent=4
    ))

    print("\nTotal Skills:", len(result["skills"]))

except Exception as error:
    print("Error:", error)
