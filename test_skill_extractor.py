from src.skill_extractor import extract_skills, get_all_skills

smaple_resume = """
VAIBHAV PATIL

Computer Science Engineering Student.

Technical Skills:
Python, Java, C++, SQL, React, FastAPI,
MongoDB, Pandas, NumPy, Scikit-learn,
Machine Learning, Deep Learning, AWS.

Projects:
Fraud Detection using Machine Learning.
AI Voice Assistant using Python.
"""

skills = extract_skills(smaple_resume)

print("\n===== Extracted Skills =====")
for category, skill_list in skills.items():
    print(f"{category}: {', '.join(skill_list)}")

print("\n===== All Skills =====")
all_skills = get_all_skills(smaple_resume)
print(', '.join(all_skills))