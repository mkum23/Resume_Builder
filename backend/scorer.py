"""
Scoring and match analysis module for candidate-to-job matching.
Calculates skill match, experience fit, and domain alignment.
"""

import logging
from typing import Tuple
from .models import (
    CandidateProfile,
    JDProfile,
    MatchAnalysis,
    SkillMatch,
)

logger = logging.getLogger(__name__)


def normalize_skill(skill: str) -> str:
    """Normalize skill name for comparison."""
    return skill.lower().strip()


def calculate_skill_match(
    candidate: CandidateProfile, jd: JDProfile
) -> Tuple[float, list, list, list]:
    """
    Calculate skill match score and identify matched/missing skills.
    
    Returns:
        Tuple of (skill_match_score, skills_matched, missing_skills, bonus_skills)
    """
    candidate_skills = {normalize_skill(s) for s in candidate.skills}
    candidate_skills.update({normalize_skill(t) for t in candidate.tools})
    
    jd_must_have = [normalize_skill(s) for s in jd.must_have_skills]
    jd_good_to_have = [normalize_skill(s) for s in jd.good_to_have_skills]
    jd_all_required = set(jd_must_have + jd_good_to_have)
    
    # Track matched skills
    skills_matched = []
    matched_must_have = 0
    matched_good_to_have = 0
    
    for skill in jd_must_have:
        if skill in candidate_skills:
            skills_matched.append(
                SkillMatch(
                    skill=skill,
                    candidate_has=True,
                    required=True,
                    match_type="must_have"
                )
            )
            matched_must_have += 1
        else:
            skills_matched.append(
                SkillMatch(
                    skill=skill,
                    candidate_has=False,
                    required=True,
                    match_type="must_have"
                )
            )
    
    for skill in jd_good_to_have:
        if skill in candidate_skills:
            skills_matched.append(
                SkillMatch(
                    skill=skill,
                    candidate_has=True,
                    required=False,
                    match_type="good_to_have"
                )
            )
            matched_good_to_have += 1
        else:
            skills_matched.append(
                SkillMatch(
                    skill=skill,
                    candidate_has=False,
                    required=False,
                    match_type="good_to_have"
                )
            )
    
    # Find bonus skills (candidate has but not required)
    bonus_skills = [
        skill for skill in candidate_skills
        if skill not in jd_all_required
    ]
    
    # Missing must-have skills
    missing_must_have = [
        skill for skill in jd_must_have
        if skill not in candidate_skills
    ]
    
    # Calculate score
    total_required = len(jd_must_have) + len(jd_good_to_have)
    if total_required == 0:
        skill_match_score = 50.0  # Neutral score if no skills specified
    else:
        # Must-have skills are weighted more heavily (70% of score)
        must_have_weight = 0.7
        good_to_have_weight = 0.3
        
        if len(jd_must_have) > 0:
            must_have_match_ratio = matched_must_have / len(jd_must_have)
        else:
            must_have_match_ratio = 1.0
        
        if len(jd_good_to_have) > 0:
            good_to_have_match_ratio = matched_good_to_have / len(jd_good_to_have)
        else:
            good_to_have_match_ratio = 1.0
        
        skill_match_score = (
            must_have_match_ratio * must_have_weight +
            good_to_have_match_ratio * good_to_have_weight
        ) * 100
    
    return skill_match_score, skills_matched, missing_must_have, bonus_skills


def calculate_experience_match(
    candidate: CandidateProfile, jd: JDProfile
) -> float:
    """
    Calculate experience level match score.
    
    Returns:
        Experience match score (0-100)
    """
    if candidate.years_of_experience is None or jd.required_experience is None:
        return 50.0  # Neutral if data missing
    
    try:
        # Parse required experience string (e.g., "5+ years", "3-5 years")
        required_exp_lower = jd.required_experience.lower().strip()
        
        # Extract minimum required years
        min_required = None
        if "+" in required_exp_lower:
            # Format: "5+ years"
            parts = required_exp_lower.split("+")
            try:
                min_required = float(parts[0].strip())
            except ValueError:
                return 50.0
        elif "-" in required_exp_lower:
            # Format: "3-5 years"
            parts = required_exp_lower.split("-")
            try:
                min_required = float(parts[0].strip())
            except ValueError:
                return 50.0
        else:
            # Try to extract any number
            import re
            match = re.search(r'\d+', required_exp_lower)
            if match:
                min_required = float(match.group())
        
        if min_required is None:
            return 50.0
        
        # Calculate score based on experience gap
        experience_gap = candidate.years_of_experience - min_required
        
        if experience_gap >= 0:
            # Candidate meets or exceeds requirement
            # Scale: perfect match at min_required, cap at 100 after 2x min_required
            score = min(100.0, 50.0 + (experience_gap / max(min_required, 1)) * 50.0)
        else:
            # Candidate below requirement
            # Score decreases as gap increases
            score = max(0.0, 50.0 + (experience_gap / max(min_required, 1)) * 50.0)
        
        return score
    
    except Exception as e:
        logger.warning(f"Error calculating experience match: {e}")
        return 50.0


def calculate_domain_match(candidate: CandidateProfile, jd: JDProfile) -> float:
    """
    Calculate domain expertise alignment score.
    
    Returns:
        Domain match score (0-100)
    """
    if not jd.domains:
        return 50.0  # Neutral if no domain specified in JD
    
    if not candidate.domains:
        return 25.0  # Low score if candidate has no domains
    
    candidate_domains = {d.lower().strip() for d in candidate.domains}
    jd_domains = {d.lower().strip() for d in jd.domains}
    
    # Calculate intersection
    matching_domains = candidate_domains.intersection(jd_domains)
    
    if len(jd_domains) == 0:
        return 50.0
    
    match_ratio = len(matching_domains) / len(jd_domains)
    score = match_ratio * 100
    
    return score


def generate_match_analysis(
    candidate: CandidateProfile, jd: JDProfile
) -> MatchAnalysis:
    """
    Generate comprehensive match analysis between candidate and job.
    
    Args:
        candidate: Extracted candidate profile
        jd: Extracted job description profile
    
    Returns:
        MatchAnalysis object with scores and details
    """
    try:
        logger.info(f"Generating match analysis for candidate vs job")
        
        # Calculate individual scores
        skill_score, skills_matched, missing_must_have, bonus_skills = calculate_skill_match(
            candidate, jd
        )
        experience_score = calculate_experience_match(candidate, jd)
        domain_score = calculate_domain_match(candidate, jd)
        
        # Calculate overall score (weighted average)
        overall_score = (
            skill_score * 0.5 +
            experience_score * 0.3 +
            domain_score * 0.2
        )
        
        # Build domain alignment info
        candidate_domains = {d.lower().strip() for d in candidate.domains}
        jd_domains = {d.lower().strip() for d in jd.domains}
        domain_alignment = list(candidate_domains.intersection(jd_domains))
        
        # Determine experience gap
        experience_gap = None
        if candidate.years_of_experience is not None and jd.required_experience:
            try:
                import re
                match = re.search(r'\d+', jd.required_experience)
                if match:
                    required = float(match.group())
                    diff = candidate.years_of_experience - required
                    if diff > 0:
                        experience_gap = f"{diff:.1f} years above requirement"
                    elif diff < 0:
                        experience_gap = f"{abs(diff):.1f} years below requirement"
                    else:
                        experience_gap = "Meets requirement exactly"
            except Exception as e:
                logger.debug(f"Error calculating experience gap: {e}")
        
        # Build summary
        summary_parts = []
        
        match_percentage = int(overall_score)
        if match_percentage >= 80:
            summary_parts.append(f"Strong match ({match_percentage}%)")
        elif match_percentage >= 60:
            summary_parts.append(f"Good match ({match_percentage}%)")
        elif match_percentage >= 40:
            summary_parts.append(f"Moderate match ({match_percentage}%)")
        else:
            summary_parts.append(f"Weak match ({match_percentage}%)")
        
        # Add skill details
        if missing_must_have:
            summary_parts.append(
                f"Missing {len(missing_must_have)} must-have skill(s): {', '.join(missing_must_have[:3])}"
            )
        else:
            summary_parts.append("Has all must-have skills")
        
        # Add experience details
        if experience_gap:
            summary_parts.append(f"Experience: {experience_gap}")
        
        # Add domain details
        if domain_alignment:
            summary_parts.append(
                f"Domain expertise in: {', '.join(domain_alignment[:2])}"
            )
        
        summary = ". ".join(summary_parts)
        
        match_analysis = MatchAnalysis(
            overall_score=min(100.0, max(0.0, overall_score)),
            skill_match_score=min(100.0, max(0.0, skill_score)),
            experience_match_score=min(100.0, max(0.0, experience_score)),
            domain_match_score=min(100.0, max(0.0, domain_score)),
            skills_matched=skills_matched,
            missing_must_have_skills=missing_must_have,
            bonus_skills=bonus_skills,
            experience_gap=experience_gap,
            domain_alignment=domain_alignment,
            summary=summary,
        )
        
        logger.info(
            f"Match analysis generated: overall_score={match_analysis.overall_score:.1f}, "
            f"skill_score={skill_score:.1f}, exp_score={experience_score:.1f}, "
            f"domain_score={domain_score:.1f}"
        )
        
        return match_analysis
    
    except Exception as e:
        logger.error(f"Failed to generate match analysis: {e}", exc_info=True)
        raise
