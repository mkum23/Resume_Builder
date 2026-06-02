from .question_generator import generate_questions
from .models import ScreeningPlan

def build_screening_plan(candidate, jd, match_analysis):

    # Extract matched must-have skills from skills_matched
    matched_must_have = [
        skill_match.skill for skill_match in match_analysis.skills_matched
        if skill_match.candidate_has and skill_match.required
    ]

    focus_areas = list(set(
        matched_must_have +
        match_analysis.missing_must_have_skills
    ))

    questions = generate_questions(candidate, jd, match_analysis)

    return ScreeningPlan(
        screening_type="L1 Technical Screening",
        focus_areas=focus_areas[:6],
        estimated_duration_minutes=30,
        questions=questions
    )