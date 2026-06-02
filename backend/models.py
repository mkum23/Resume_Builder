from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class Evidence(BaseModel):
    field: str
    snippet: str


class CandidateProfile(BaseModel):
    name: Optional[str] = None
    current_role: Optional[str] = None
    years_of_experience: Optional[float] = None
    skills: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    domains: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    client_experience: List[str] = Field(default_factory=list)
    evidence: List[Evidence] = Field(default_factory=list)


class JDProfile(BaseModel):
    job_title: Optional[str] = None
    required_experience: Optional[str] = None
    must_have_skills: List[str] = Field(default_factory=list)
    good_to_have_skills: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    domains: List[str] = Field(default_factory=list)
    focus_areas: List[str] = Field(default_factory=list)
    evidence: List[Evidence] = Field(default_factory=list)


class SkillMatch(BaseModel):
    """Represents a matched skill between candidate and JD"""
    skill: str
    candidate_has: bool
    required: bool
    match_type: str = Field(description="'must_have', 'good_to_have', or 'bonus'")


class MatchAnalysis(BaseModel):
    """Detailed match analysis between candidate and job description"""
    overall_score: float = Field(ge=0, le=100, description="Overall match score 0-100")
    skill_match_score: float = Field(ge=0, le=100, description="Skill matching score")
    experience_match_score: float = Field(ge=0, le=100, description="Experience level match score")
    domain_match_score: float = Field(ge=0, le=100, description="Domain expertise match score")
    skills_matched: List[SkillMatch] = Field(default_factory=list)
    missing_must_have_skills: List[str] = Field(default_factory=list)
    bonus_skills: List[str] = Field(default_factory=list)
    experience_gap: Optional[str] = None
    domain_alignment: List[str] = Field(default_factory=list)
    summary: str = Field(description="Human-readable summary of the match")


class AnalyzeResponse(BaseModel):
    candidate: CandidateProfile
    jd: JDProfile
    match_analysis: Optional[MatchAnalysis] = None
    warnings: List[str] = Field(default_factory=list)
    cv_last_author: Optional[str] = Field(None, description="Last author/modifier of the CV document")


class ScreeningQuestion(BaseModel):
    category: str
    skill: Optional[str] = None
    question: str
    expected_answer: str
    difficulty: str


class ScreeningPlan(BaseModel):
    screening_type: str
    focus_areas: list[str]
    estimated_duration_minutes: int
    questions: list[ScreeningQuestion]
