import re
from typing import List, Tuple
from .models import CandidateProfile, JDProfile, Evidence
from .normalizer import normalize_text, normalize_skills
from .skill_taxonomy import CANONICAL_SKILLS, DOMAINS, CLIENT_KEYWORDS


def _find_years_experience(text: str):
    """
    Finds patterns like:
    - '10 years'
    - '10+ years'
    - 'over 10 years'
    """
    t = text.lower()
    patterns = [
        r"(\d{1,2}(\.\d+)?)\s*\+?\s*years",
        r"over\s*(\d{1,2}(\.\d+)?)\s*years",
        r"(\d{1,2}(\.\d+)?)\s*\+?\s*yrs",
    ]
    for p in patterns:
        m = re.search(p, t)
        if m:
            return float(m.group(1))
    return None


def _extract_skill_tokens(text: str) -> List[str]:
    """
    Simple scan: if a synonym appears in text, add the canonical.
    """
    t = normalize_text(text)
    found = []
    for canon, synonyms in CANONICAL_SKILLS.items():
        for syn in synonyms + [canon]:
            syn_norm = normalize_text(syn)
            # word boundary-ish match
            if re.search(rf"(^|[^a-z0-9]){re.escape(syn_norm)}([^a-z0-9]|$)", t):
                found.append(syn_norm)
                break
    return found


def _extract_domains(text: str) -> List[str]:
    t = normalize_text(text)
    found = []
    for d in DOMAINS:
        if re.search(rf"(^|[^a-z0-9]){re.escape(d)}([^a-z0-9]|$)", t):
            found.append(d)
    return sorted(set(found))


def _extract_client_experience_snippets(text: str) -> List[str]:
    """
    Pull short evidence snippets around client keywords.
    """
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    hits = []
    for line in lines:
        ln = line.lower()
        if any(k in ln for k in CLIENT_KEYWORDS):
            hits.append(line[:220])
    return hits[:5]


def _extract_name(text: str) -> str:
    """
    Extract candidate name from CV text.
    Searches comprehensively through headers and entire document for names.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return None

    # List of keywords that indicate non-name content
    section_headers = [
        "resume", "cv", "curriculum", "vitae", "summary", "profile", "objective",
        "experience", "education", "skills", "projects", "certifications", "awards",
        "languages", "references", "contact", "achievements", "responsibilities",
        "technical skills", "tools", "frameworks", "databases", "methodologies"
    ]

    # 1. Look for explicit "Name:" patterns anywhere in document
    for line in lines[:50]:
        line_lower = line.lower()
        match = re.search(r"^name\s*[:=]\s*(.+)", line_lower, re.IGNORECASE)
        if match:
            name = match.group(1).strip()
            if name and len(name) < 100 and "@" not in name:
                return name

    # 2. Check first 5 lines for potential names (header area)
    for idx in range(min(5, len(lines))):
        line = lines[idx]
        line_lower = line.lower()
        
        # Skip obvious non-name headers
        if any(header in line_lower for header in section_headers):
            continue
        if "@" in line or len(line) > 100 or line.count("|") > 2:
            continue
        
        words = line.split()
        if 1 <= len(words) <= 4:
            # Check if looks like a name (capitalized words)
            cap_count = sum(1 for w in words if w and w[0].isupper())
            if cap_count >= len(words) - 1:
                return line

    # 3. Search through entire document for standalone capitalized phrases
    # that look like names (typically in upper sections)
    for idx, line in enumerate(lines[:30]):
        line_lower = line.lower()
        
        # Skip section headers, contact info, and metadata
        if any(header in line_lower for header in section_headers):
            continue
        if any(x in line_lower for x in ["phone", "email", "mobile", "whatsapp", "website", "linkedin", "github"]):
            continue
        if "@" in line or len(line) > 100:
            continue
        
        words = line.split()
        # Single word or 2-4 word combinations
        if 1 <= len(words) <= 4:
            # Check if all/most words are capitalized (name pattern)
            cap_words = [w for w in words if w and w[0].isupper()]
            if len(cap_words) >= max(1, len(words) - 1):  # Allow 1 lowercase for prefixes like "van", "de"
                # Additional check: not purely numeric or special chars
                if any(c.isalpha() for c in line):
                    return line

    # 4. Look through contact sections at top for names
    for idx in range(min(20, len(lines))):
        line = lines[idx]
        line_lower = line.lower()
        
        # If we find contact indicators, extract potential names nearby
        if any(x in line_lower for x in ["contact", "about", "personal info"]):
            # Check next few lines
            for next_idx in range(idx + 1, min(idx + 4, len(lines))):
                next_line = lines[next_idx].strip()
                if next_line and len(next_line) < 100 and "@" not in next_line:
                    next_lower = next_line.lower()
                    if not any(x in next_lower for x in section_headers + ["phone", "email", "mobile"]):
                        words = next_line.split()
                        if 1 <= len(words) <= 4:
                            cap_count = sum(1 for w in words if w and w[0].isupper())
                            if cap_count >= len(words) - 1:
                                return next_line

    # 5. Fallback: search entire document for any line that's purely capitalized names
    # This catches names anywhere in the document
    for line in lines:
        line_lower = line.lower()
        
        # Skip obvious non-name content
        if len(line) > 100 or "@" in line:
            continue
        if any(header in line_lower for header in section_headers):
            continue
        if any(x in line_lower for x in ["phone", "email", "mobile", "whatsapp", "website", "linkedin", "github", "role:", "position:", "title:"]):
            continue
        
        words = line.split()
        if 1 <= len(words) <= 4 and all(c.isalpha() or c.isspace() or c == "-" or c == "'" for c in line):
            # Check if capitalized
            cap_count = sum(1 for w in words if w and w[0].isupper())
            if cap_count >= len(words):
                # Double-check: has alphabetic characters
                if any(c.isalpha() for c in line):
                    return line

    # 6. Last resort: first alphabetic line that isn't metadata
    for line in lines[:20]:
        if line and len(line) < 100 and "@" not in line:
            line_lower = line.lower()
            if not any(x in line_lower for x in section_headers + ["phone", "email", "contact"]):
                if any(c.isalpha() for c in line) and line[0].isupper():
                    words = line.split()
                    if 1 <= len(words) <= 5:
                        return line

    return None


def _extract_current_role(text: str) -> str:
    """
    Extract current role/position from CV text.
    More aggressive search with multiple fallbacks.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    
    role_keywords = [
        "engineer", "developer", "analyst", "manager", "architect", "consultant", 
        "specialist", "lead", "senior", "junior", "principal", "director", "officer",
        "programmer", "coder", "admin", "technician", "coordinator", "associate",
        "scientist", "researcher", "administrator", "data engineer", "software engineer"
    ]

    # 1. Look for explicit "Role:", "Position:", "Title:" patterns
    role_patterns = [
        r"current\s+role\s*:\s*(.+)",
        r"position\s*:\s*(.+)",
        r"job\s+title\s*:\s*(.+)",
        r"title\s*:\s*(.+)",
        r"role\s*:\s*(.+)",
        r"designation\s*:\s*(.+)",
    ]

    for line in lines[:30]:
        line_lower = line.lower()
        for pattern in role_patterns:
            match = re.search(pattern, line_lower, re.IGNORECASE)
            if match:
                role = match.group(1).strip()
                if role and len(role) < 200 and "@" not in role:
                    return role

    # 2. Second line often contains role in modern resumes (after name)
    if len(lines) > 1:
        second_line = lines[1]
        if len(second_line) < 200 and any(kw in second_line.lower() for kw in role_keywords):
            if "@" not in second_line and len(second_line.split()) >= 2:
                return second_line

    # 3. Scan first 10 lines for strong role indicators
    for idx in range(1, min(10, len(lines))):
        line = lines[idx]
        line_lower = line.lower()
        
        # Skip obvious non-role lines
        if "@" in line or "email" in line_lower or "phone" in line_lower:
            continue
        
        # Check for role keywords
        if any(kw in line_lower for kw in role_keywords):
            if len(line) < 200 and len(line.split()) >= 2:
                return line

    # 4. Look for lines after "EXPERIENCE" or "PROFESSIONAL EXPERIENCE"
    for idx, line in enumerate(lines):
        if "professional experience" in line.lower() or "work experience" in line.lower():
            # Next few non-empty lines likely contain roles
            for next_idx in range(idx + 1, min(idx + 5, len(lines))):
                next_line = lines[next_idx].strip()
                if next_line and len(next_line) < 200:
                    if any(kw in next_line.lower() for kw in role_keywords):
                        if "@" not in next_line:
                            return next_line

    # 5. Last resort: find any line in first 15 with role keyword that looks reasonable
    for line in lines[:15]:
        line_lower = line.lower()
        if any(kw in line_lower for kw in role_keywords):
            if 0 < len(line) < 200 and "@" not in line and len(line.split()) >= 2:
                return line

    return None


def extract_candidate_profile(cv_text: str) -> CandidateProfile:
    name = _extract_name(cv_text)
    current_role = _extract_current_role(cv_text)
    years = _find_years_experience(cv_text)
    raw_skill_tokens = _extract_skill_tokens(cv_text)
    skills = normalize_skills(raw_skill_tokens)
    domains = _extract_domains(cv_text)
    client_snips = _extract_client_experience_snippets(cv_text)

    evidence = []
    if name:
        evidence.append(Evidence(field="name", snippet=f"Extracted name: {name}"))
    if current_role:
        evidence.append(Evidence(field="current_role", snippet=f"Extracted role: {current_role}"))
    if years is not None:
        evidence.append(Evidence(field="years_of_experience", snippet=f"Detected ~{years} years from CV text."))

    for s in skills[:10]:
        evidence.append(Evidence(field="skills", snippet=f"Detected skill: {s}"))

    for d in domains[:5]:
        evidence.append(Evidence(field="domains", snippet=f"Detected domain: {d}"))

    for cs in client_snips:
        evidence.append(Evidence(field="client_experience", snippet=cs))

    return CandidateProfile(
        name=name,
        current_role=current_role,
        years_of_experience=years,
        skills=skills,
        domains=domains,
        client_experience=client_snips,
        evidence=evidence
    )


def extract_jd_profile(jd_text: str) -> JDProfile:
    # Basic JD title heuristic: first non-empty line
    lines = [x.strip() for x in jd_text.splitlines() if x.strip()]
    job_title = lines[0] if lines else None

    required_exp = None
    m = re.search(r"(\d{1,2}\s*-\s*\d{1,2}|\d{1,2}\+?)\s*years", jd_text.lower())
    if m:
        required_exp = m.group(0)

    raw_skill_tokens = _extract_skill_tokens(jd_text)
    skills = normalize_skills(raw_skill_tokens)
    domains = _extract_domains(jd_text)

    evidence = []
    if job_title:
        evidence.append(Evidence(field="job_title", snippet=job_title[:200]))
    if required_exp:
        evidence.append(Evidence(field="required_experience", snippet=f"Detected: {required_exp}"))
    for s in skills[:10]:
        evidence.append(Evidence(field="must_have_skills", snippet=f"Detected skill: {s}"))
    for d in domains[:5]:
        evidence.append(Evidence(field="domains", snippet=f"Detected domain: {d}"))

    # For Day 2, we'll place all detected skills in must_have_skills; Day 3 we'll split must-have vs good-to-have using JD sections or LLM.
    return JDProfile(
        job_title=job_title,
        required_experience=required_exp,
        must_have_skills=skills,
        domains=domains,
        evidence=evidence
    )
