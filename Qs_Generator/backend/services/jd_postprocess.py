import re
import unicodedata

# Adjust this import to wherever the schema file lives in your project.
from schemas.job_extraction import Importance, JobExtraction

# Every dash-like character (including the non-breaking hyphen U+2011) -> plain "-"
_DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"), "-")
_QUOTES = {
    ord("\u2018"): "'",
    ord("\u2019"): "'",
    ord("\u201c"): '"',
    ord("\u201d"): '"',
}

_RANK = {
    Importance.REQUIRED: 4,
    Importance.PREFERRED: 3,
    Importance.OPTIONAL: 2,
    Importance.MENTIONED: 1,
}
_PLACEHOLDER = re.compile(r"^(not specified|n/?a|none|unspecified|tbd)\b", re.I)


def normalize_text(text: str) -> str:
    """Unicode-normalize, unify dashes/quotes, collapse whitespace."""
    text = unicodedata.normalize("NFKC", text).translate(_DASHES).translate(_QUOTES)
    return re.sub(r"\s+", " ", text).strip()


def _cmp(text: str) -> str:
    return normalize_text(text).lower()


def preprocess_jd(text: str) -> str:
    """Run this BEFORE sending the JD to the model (and reuse the result in clean_extraction)."""
    text = unicodedata.normalize("NFKC", text).translate(_DASHES).translate(_QUOTES)
    text = re.sub(r"\{\+\s*\d+\s*more\}", "", text)  # "{+ 19 more}" truncation marker
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _evidence_ok(evidence: str, jd_cmp: str) -> bool:
    ev = _cmp(evidence)
    return bool(ev) and "..." not in ev and "\u2026" not in ev and ev in jd_cmp


def clean_extraction(extraction: JobExtraction, jd_text: str):
    """
    - Drops items whose evidence is not a verbatim quote of the JD.
    - Removes placeholder / blank-field entries.
    - Normalizes skill names and merges duplicate skills (strongest importance wins).
    - Promotes 'mentioned' skills to 'required' unless they come from a responsibility.
    Returns (cleaned_extraction, warnings).
    """
    jd_cmp = _cmp(jd_text)
    warnings: list[str] = []

    # --- education / experience / responsibilities: evidence check only ---
    education = []
    for e in extraction.education:
        if _evidence_ok(e.evidence, jd_cmp):
            education.append(e)
        else:
            warnings.append("education item dropped: evidence not found verbatim in JD")

    experience = []
    for e in extraction.experience:
        if _evidence_ok(e.evidence, jd_cmp):
            experience.append(e)
        else:
            warnings.append(f"experience '{e.description}' dropped: evidence not found")

    responsibilities = []
    for r in extraction.responsibilities:
        if _evidence_ok(r.evidence, jd_cmp):
            responsibilities.append(r)
        else:
            warnings.append("responsibility dropped: evidence not found verbatim in JD")

    resp_cmp = [_cmp(r.evidence) for r in responsibilities]

    def _from_responsibility(evidence: str) -> bool:
        ev = _cmp(evidence)
        return any(ev in r or r in ev for r in resp_cmp)

    # --- skills: validate evidence, fix 'mentioned', normalize, dedupe ---
    merged = {}
    for s in extraction.skills:
        if not _evidence_ok(s.evidence, jd_cmp):
            warnings.append(
                f"skill '{s.name}' dropped: evidence not found verbatim in JD"
            )
            continue

        importance = s.importance
        if importance == Importance.MENTIONED and not _from_responsibility(s.evidence):
            warnings.append(f"skill '{s.name}' promoted from mentioned to required")
            importance = Importance.REQUIRED

        name = normalize_text(s.name)
        s = s.model_copy(
            update={
                "name": name,
                "importance": importance,
                "examples": [normalize_text(e) for e in s.examples],
            }
        )

        key = name.lower()
        prev = merged.get(key)
        if prev is None:
            merged[key] = s
            continue
        winner = s if _RANK[s.importance] > _RANK[prev.importance] else prev
        merged[key] = winner.model_copy(
            update={"examples": sorted(set(prev.examples) | set(s.examples))}
        )
    skills = list(merged.values())

    # --- additional requirements: evidence check + placeholder / blank-field removal ---
    additional = []
    for a in extraction.additional_requirements:
        req = normalize_text(a.requirement)
        if _PLACEHOLDER.match(req) or req.endswith("?"):
            warnings.append(
                f"additional requirement '{a.category}' dropped: placeholder/blank field"
            )
            continue
        if not _evidence_ok(a.evidence, jd_cmp):
            warnings.append(
                f"additional requirement '{a.category}' dropped: evidence not found"
            )
            continue
        additional.append(a)

    cleaned = extraction.model_copy(
        update={
            "skills": skills,
            "education": education,
            "experience": experience,
            "responsibilities": responsibilities,
            "additional_requirements": additional,
        }
    )
    return cleaned, warnings
