STRONG_LEVELS = {"exact", "very_strong", "strong", "good"}
PARTIAL_LEVELS = {"partial", "weak"}

VERDICTS = [
    (80, "Strong fit"),
    (60, "Good fit"),
    (40, "Partial fit"),
    (20, "Weak fit"),
    (0, "Poor fit"),
]


def _verdict(percentage: float) -> str:
    for minimum, label in VERDICTS:
        if percentage >= minimum:
            return label
    return "Poor fit"


def summarize_score(results: list[dict]) -> dict:
    if not results:
        return {
            "match_percentage": 0.0,
            "verdict": "Poor fit",
            "skills_evaluated": 0,
            "level_counts": {},
            "strong_skills": [],
            "partial_skills": [],
            "missing_skills": [],
            "needs_review": [],
        }

    total_weight = sum(r.get("weight", 1.0) for r in results)
    weighted = sum(r["credit"] * r.get("weight", 1.0) for r in results)
    percentage = round(weighted / total_weight * 100, 1)

    level_counts = {}
    for r in results:
        level_counts[r["level"]] = level_counts.get(r["level"], 0) + 1

    return {
        "match_percentage": percentage,
        "verdict": _verdict(percentage),
        "skills_evaluated": len(results),
        "level_counts": level_counts,
        "strong_skills": [
            r["required_skill"] for r in results if r["level"] in STRONG_LEVELS
        ],
        "partial_skills": [
            r["required_skill"] for r in results if r["level"] in PARTIAL_LEVELS
        ],
        "missing_skills": [
            r["required_skill"] for r in results if r["level"] == "none"
        ],
        "needs_review": [r["required_skill"] for r in results if r.get("uncertain")],
    }
