import io
import pandas as pd

def build_excel_report(candidate, jd, match_analysis, screening_plan, recommendation: str) -> bytes:
    output = io.BytesIO()

    summary_df = pd.DataFrame([{
        "overall_score": match_analysis.overall_score,
        "recommendation": recommendation,
        "candidate_years": candidate.years_of_experience,
        "candidate_domains": ", ".join(candidate.domains),
        "jd_title": jd.job_title,
        "jd_required_experience": jd.required_experience
    }])

    skills_df = pd.DataFrame({
        "matched_must_have": match_analysis.matched_must_have_skills,
    })
    missing_df = pd.DataFrame({
        "missing_or_weak": match_analysis.missing_or_weak_skills
    })

    client_df = pd.DataFrame([{
        "client_score": match_analysis.client_experience_match.score,
        "status": match_analysis.client_experience_match.status,
        "evidence": match_analysis.client_experience_match.evidence_from_cv,
        "weightage": match_analysis.client_experience_match.weightage_applied
    }])

    questions_df = pd.DataFrame([{
        "category": q.category,
        "skill": q.skill,
        "question": q.question,
        "expected_answer": q.expected_answer,
        "difficulty": q.difficulty
    } for q in screening_plan.questions])

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df.to_excel(writer, index=False, sheet_name="Summary")
        skills_df.to_excel(writer, index=False, sheet_name="Matched_Skills")
        missing_df.to_excel(writer, index=False, sheet_name="Missing_Skills")
        client_df.to_excel(writer, index=False, sheet_name="Client_Experience")
        questions_df.to_excel(writer, index=False, sheet_name="L1_Questions")

    return output.getvalue()
