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
    print(f"\n{category}:")
    for skill in skill_list:
        print(" -", skill)

# Extract all skills
print("\n========== ALL SKILLS ==========")
print(get_all_skills(smaple_resume))