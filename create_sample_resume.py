from docx import Document

doc = Document()

doc.add_heading("VAIBHAV PATIL", 0)

doc.add_paragraph("Email: vaibhav@example.com")
doc.add_paragraph("Phone: +91 1234567890")

doc.add_heading("Career Objective", level=1)
doc.add_paragraph(
    "Computer Science Engineering student "
    "specializing in Data Science.\n"
)

doc.add_heading("Skills", level=1)
doc.add_paragraph(
    "- Programming Languages: Python, Java, C++\n"
    "- Data Analysis: Pandas, NumPy, Matplotlib\n"
    "- Machine Learning: Scikit-learn, TensorFlow\n"
    "- Web Development: HTML, CSS, JavaScript\n"
)

doc.add_heading("Education", level=1)
doc.add_paragraph(
    "- Bachelor of Engineering in Computer Science\n"
    "  JSPM University, 2024-2028\n"
)

doc.add_heading("Projects", level=1)
doc.add_paragraph(
    "AI Resume Screening System\n"
    "Fraud Detection Analysis\n"
    "Jarvis AI Assistant"
)

doc.add_heading("Work Experience", level=1)
doc.add_paragraph("Fresher\n")

doc.save("data/sample_resumes/sample_resume.docx")

print("Sample resume created successfully: data/sample_resumes/sample_resume.docx")