from .question_templates import QUESTION_BANK
from .question_config import QUESTION_CATEGORIES

def generate_questions(candidate, jd, match_analysis):
    questions = []

    # 1. Questions for matched must-have skills
    matched_must_have = [
        skill_match.skill for skill_match in match_analysis.skills_matched
        if skill_match.candidate_has and skill_match.required
    ]
    
    for skill in matched_must_have:
        if skill in QUESTION_BANK:
            questions.append(QUESTION_BANK[skill])

    # 2. Questions for weak / missing skills
    for skill in match_analysis.missing_must_have_skills[:2]:
        q = {
            "category": QUESTION_CATEGORIES["weak_area_probe"],
            "skill": skill,
            "question": f"You have limited exposure to {skill}. Can you explain its basic concepts?",
            "expected_answer": f"Candidate should demonstrate foundational understanding of {skill}.",
            "difficulty": "L1"
        }
        questions.append(q)

    # 3. Project validation question
    questions.append({
        "category": QUESTION_CATEGORIES["project_validation"],
        "skill": "Projects",
        "question": "Can you describe one recent project you worked on and your responsibilities?",
        "expected_answer": "Candidate should clearly explain project scope, role, technologies used, and challenges.",
        "difficulty": "L1"
    })

    # 4. Client/domain question (if applicable)
    if candidate.client_experience:
        questions.append({
            "category": QUESTION_CATEGORIES["client_domain"],
            "skill": "Client Experience",
            "question": "Can you describe your interaction with clients or stakeholders in your previous role?",
            "expected_answer": "Candidate should explain communication, delivery expectations, and collaboration.",
            "difficulty": "L1"
        })

    return questions