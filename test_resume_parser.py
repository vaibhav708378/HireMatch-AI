from src.resume_parser import parse_resume
import json

resume_path = "data/sample_resumes/sample_resume.docx"

try:
    result = parse_resume(resume_path)
    print("\n============== Extracted Resume Data ==============")

    print(json.dumps(result, indent=4, ensure_ascii=False))

except Exception as e:
    print(f"Error occurred while parsing the resume: {e}")
