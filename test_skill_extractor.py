
from src.skill_extractor import extract_skills, get_all_skills

sample_resume = """
VAIBHAV PATIL

Computer Science Engineering student.

Technical Skills:
Python, Java, C++, SQL, React, FastAPI,
MongoDB, Pandas, NumPy, Scikit-learn,
Machine Learning, Deep Learning, AWS.
"""

skills = extract_skills(sample_resume)

print("\n========== EXTRACTED SKILLS ==========")

for category, skill_list in skills.items():

    print(f"\n{category}:")

    for skill in skill_list:
        print(" -", skill)


print("\n========== ALL SKILLS ==========")

all_skills = get_all_skills(sample_resume)

print(all_skills)

print("\nTotal Skills:", len(all_skills))
