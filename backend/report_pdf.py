from reportlab.lib.pagesizes import LETTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib import colors
import io

def build_pdf_report(candidate, jd, match_analysis, screening_plan, recommendation: str | None = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=LETTER)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("<b>Resume Screening Report</b>", styles["Title"]))
    story.append(Spacer(1, 0.2 * inch))

    # Summary block
    story.append(Paragraph("<b>Summary</b>", styles["Heading2"]))
    story.append(Paragraph(f"<b>Overall Score:</b> {match_analysis.overall_score:.1f}/100", styles["Normal"]))
    
    # Generate recommendation based on score if not provided
    if recommendation is None:
        if match_analysis.overall_score >= 80:
            recommendation = "Strong Match - Recommend for interview"
        elif match_analysis.overall_score >= 60:
            recommendation = "Good Match - Consider for interview"
        elif match_analysis.overall_score >= 40:
            recommendation = "Moderate Match - May require additional evaluation"
        else:
            recommendation = "Weak Match - Not recommended"
    
    story.append(Paragraph(f"<b>Recommendation:</b> {recommendation}", styles["Normal"]))
    story.append(Spacer(1, 0.15 * inch))

    # Candidate / JD
    story.append(Paragraph("<b>Candidate Summary</b>", styles["Heading2"]))
    story.append(Paragraph(f"Name: {candidate.name or 'Not specified'}", styles["Normal"]))
    story.append(Paragraph(f"Current Role: {candidate.current_role or 'Not specified'}", styles["Normal"]))
    story.append(Paragraph(f"Years of Experience: {candidate.years_of_experience or 'Not specified'}", styles["Normal"]))
    story.append(Paragraph(f"Skills: {', '.join(candidate.skills) if candidate.skills else 'None specified'}", styles["Normal"]))
    story.append(Paragraph(f"Domains: {', '.join(candidate.domains) if candidate.domains else 'None specified'}", styles["Normal"]))
    story.append(Spacer(1, 0.15 * inch))

    story.append(Paragraph("<b>Job Description Summary</b>", styles["Heading2"]))
    story.append(Paragraph(f"Job Title: {jd.job_title or 'Not specified'}", styles["Normal"]))
    story.append(Paragraph(f"Required Experience: {jd.required_experience or 'Not specified'}", styles["Normal"]))
    story.append(Paragraph(f"Must-have Skills: {', '.join(jd.must_have_skills) if jd.must_have_skills else 'None specified'}", styles["Normal"]))
    story.append(Paragraph(f"Good-to-have Skills: {', '.join(jd.good_to_have_skills) if jd.good_to_have_skills else 'None specified'}", styles["Normal"]))
    story.append(Spacer(1, 0.15 * inch))

    # Match Table
    story.append(Paragraph("<b>CV-to-JD Match Analysis</b>", styles["Heading2"]))
    
    # Extract matched must-have skills from skills_matched
    matched_must_have = [
        skill_match.skill for skill_match in match_analysis.skills_matched
        if skill_match.candidate_has and skill_match.required
    ]
    
    table_data = [
        ["Skill Match Score", f"{match_analysis.skill_match_score:.1f}/100"],
        ["Experience Match Score", f"{match_analysis.experience_match_score:.1f}/100"],
        ["Domain Match Score", f"{match_analysis.domain_match_score:.1f}/100"],
        ["Matched Must-have Skills", ", ".join(matched_must_have) or "None"],
        ["Missing Must-have Skills", ", ".join(match_analysis.missing_must_have_skills) or "None"],
        ["Bonus Skills", ", ".join(match_analysis.bonus_skills) or "None"],
        ["Experience Gap", match_analysis.experience_gap or "Not available"],
        ["Domain Alignment", ", ".join(match_analysis.domain_alignment) or "None"],
    ]

    t = Table(table_data, colWidths=[2.2 * inch, 4.8 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.whitesmoke, colors.white]),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.2 * inch))

    # Screening Plan
    story.append(Paragraph("<b>L1 Technical Screening Plan</b>", styles["Heading2"]))
    story.append(Paragraph(f"Screening Type: {screening_plan.screening_type}", styles["Normal"]))
    story.append(Paragraph(f"Duration (minutes): {screening_plan.estimated_duration_minutes}", styles["Normal"]))
    story.append(Paragraph(f"Focus Areas: {', '.join(screening_plan.focus_areas)}", styles["Normal"]))
    story.append(Spacer(1, 0.1 * inch))

    story.append(Paragraph("<b>Interview Questions:</b>", styles["Normal"]))
    story.append(Spacer(1, 0.05 * inch))

    for i, q in enumerate(screening_plan.questions, 1):
        story.append(Paragraph(f"<b>Q{i}. {q.category}</b>" + (f" ({q.skill})" if q.skill else ""), styles["Normal"]))
        story.append(Paragraph(q.question, styles["Normal"]))
        story.append(Paragraph(f"<i>Expected Answer:</i> {q.expected_answer}", styles["Normal"]))
        story.append(Spacer(1, 0.12 * inch))

    doc.build(story)
    return buffer.getvalue()