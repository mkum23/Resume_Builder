import re
from .skill_taxonomy import CANONICAL_SKILLS


def normalize_text(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def normalize_skills(raw_tokens):
    raw = [normalize_text(x) for x in raw_tokens if x and x.strip()]
    out = set()

    for token in raw:
        for canon, synonyms in CANONICAL_SKILLS.items():
            if token == canon:
                out.add(canon)
            else:
                for syn in synonyms:
                    if token == syn:
                        out.add(canon)

    # also keep any token that looks like a tech term but wasn’t mapped (optional)
    # comment this out if you want strict taxonomy-only output
    for token in raw:
        if len(token) >= 3 and token.replace("-", "").isalnum():
            if token not in out:
                out.add(token)

    return sorted(out)
