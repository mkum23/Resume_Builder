"""
Test script for the new match analysis and scoring functionality
"""
import sys
import os

# Add backend directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from scorer import generate_match_analysis
from extractor import extract_candidate_profile, extract_jd_profile
from models import AnalyzeResponse

# Sample CV text
cv_text = """
John Smith
Senior Python Developer

Experience:
5+ years of software development
- Python, SQL, Azure, Apache Spark
- Worked with major financial institutions
- Extensive experience in data engineering

Skills:
- Python
- SQL
- Azure Data Factory
- Apache Spark
- Databricks

Education:
BS Computer Science

Certifications:
- Azure Data Engineer Associate
"""

# Sample JD text
jd_text = """
Data Engineer - Banking Sector

Job Title: Senior Data Engineer

Required Experience:
3+ years of data engineering experience

Must-Have Skills:
- Python
- SQL
- Apache Spark
- Databricks

Good-to-Have Skills:
- Azure Data Factory
- Kafka
- Delta Lake

Responsibilities:
- Design and implement data pipelines
- Work with banking data systems
- Optimize data processing

Domain: Banking
"""

print("=" * 60)
print("Testing Match Analysis and Scoring")
print("=" * 60)

# Extract profiles
print("\n1. Extracting candidate profile...")
candidate = extract_candidate_profile(cv_text)
print(f"   ✓ Name: {candidate.name}")
print(f"   ✓ Years of experience: {candidate.years_of_experience}")
print(f"   ✓ Skills: {candidate.skills}")
print(f"   ✓ Domains: {candidate.domains}")

print("\n2. Extracting JD profile...")
jd_profile = extract_jd_profile(jd_text)
print(f"   ✓ Job title: {jd_profile.job_title}")
print(f"   ✓ Required experience: {jd_profile.required_experience}")
print(f"   ✓ Must-have skills: {jd_profile.must_have_skills}")
print(f"   ✓ Good-to-have skills: {jd_profile.good_to_have_skills}")
print(f"   ✓ Domains: {jd_profile.domains}")

print("\n3. Generating match analysis...")
try:
    match_analysis = generate_match_analysis(candidate, jd_profile)
    print(f"   ✓ Overall score: {match_analysis.overall_score:.1f}/100")
    print(f"   ✓ Skill match score: {match_analysis.skill_match_score:.1f}/100")
    print(f"   ✓ Experience match score: {match_analysis.experience_match_score:.1f}/100")
    print(f"   ✓ Domain match score: {match_analysis.domain_match_score:.1f}/100")
    
    print(f"\n   Skills Matched:")
    for skill in match_analysis.skills_matched[:5]:
        status = "✓" if skill.candidate_has else "✗"
        print(f"     {status} {skill.skill} (required: {skill.required})")
    
    if match_analysis.missing_must_have_skills:
        print(f"\n   Missing Must-Have Skills: {match_analysis.missing_must_have_skills}")
    
    if match_analysis.bonus_skills:
        print(f"\n   Bonus Skills (not required): {match_analysis.bonus_skills[:3]}")
    
    if match_analysis.experience_gap:
        print(f"\n   Experience: {match_analysis.experience_gap}")
    
    if match_analysis.domain_alignment:
        print(f"\n   Domain Alignment: {match_analysis.domain_alignment}")
    
    print(f"\n   Summary: {match_analysis.summary}")
    
    print("\n✓ Match analysis generated successfully!")
    
except Exception as e:
    print(f"   ✗ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("Test Complete")
print("=" * 60)
