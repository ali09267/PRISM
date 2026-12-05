import numpy as np
from sentence_transformers import SentenceTransformer

# ----- Settings (calibrated from your two outputs; re-check with test_semantic.py) -----
MODEL_NAME = "BAAI/bge-base-en-v1.5"

# (minimum similarity, level, credit), checked from top to bottom
BANDS = [
    (0.88, "very_strong", 1.00),
    (0.82, "strong", 0.85),
    (0.77, "good", 0.65),  # above partial
    (0.73, "partial", 0.45),
    (0.70, "weak", 0.20),  # below partial
]
FLOOR = BANDS[-1][0]  # below this = no match at all
TEXT_EXTRA_FLOOR = 0.05  # long sentences are noisier, so they need a higher score
RELATED_CAP = 0.45  # "related" terms can never give more than partial credit
EXACT_SIM = 0.995
TOP_K = 3  # used by the hub check
TEXT_SOURCES = {"project_text", "experience_text"}

model = SentenceTransformer(MODEL_NAME)


def _encode(texts: list[str]) -> np.ndarray:
    return model.encode(texts, normalize_embeddings=True)


def semantic_similarity(text_a: str, text_b: str) -> float:
    """Kept so other files that import it still work."""
    if not text_a.strip() or not text_b.strip():
        raise ValueError("Text cannot be empty.")
    a, b = _encode([text_a.strip(), text_b.strip()])
    return float(a @ b)


def _band(similarity: float) -> tuple[str, float]:
    if similarity >= EXACT_SIM:
        return "exact", 1.0
    for minimum, level, credit in BANDS:
        if similarity >= minimum:
            return level, credit
    return "none", 0.0


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in text.split(". ") if s.strip()]


def build_evidence(candidate) -> list[dict]:
    """Collect every place in the profile that can prove a skill."""
    evidence = [{"text": s, "source": "skill"} for s in candidate.skills]

    for p in candidate.projects:
        evidence += [{"text": t, "source": "project_tech"} for t in p.technologies]
        if p.description:
            evidence += [
                {"text": s, "source": "project_text"} for s in _sentences(p.description)
            ]

    for e in candidate.experience:
        if e.description:
            evidence += [
                {"text": s, "source": "experience_text"}
                for s in _sentences(e.description)
            ]

    return evidence


def _no_match(name: str, closest: dict | None = None) -> dict:
    return {
        "required_skill": name,
        "credit": 0.0,
        "level": "none",
        "similarity": closest["similarity"] if closest else 0.0,
        "matched_evidence": None,
        "evidence_source": None,
        "matched_via": None,
        "via_related_term": False,
        "uncertain": False,
        "closest_rejected": closest,  # for debugging only: what came closest but was too weak
    }


def match_requirements(requirements: list[dict], evidence: list[dict]) -> list[dict]:
    """
    requirements: [{"name": "elementor", "aliases": [...], "related": [...]}]
                  (aliases and related are optional)
    evidence:     output of build_evidence()
    """
    if not requirements:
        return []
    if not evidence:
        return [_no_match(r["name"]) for r in requirements]

    ev_texts = [e["text"] for e in evidence]
    ev_emb = _encode(ev_texts)
    floors = np.array(
        [
            FLOOR + (TEXT_EXTRA_FLOOR if e["source"] in TEXT_SOURCES else 0.0)
            for e in evidence
        ]
    )

    # One row per query (the skill name, its aliases, its related terms)
    rows = []  # (requirement index, query text, is_related)
    for i, req in enumerate(requirements):
        rows.append((i, req["name"], False))
        rows += [(i, a, False) for a in req.get("aliases", [])]
        rows += [(i, r, True) for r in req.get("related", [])]

    sim = _encode([r[1] for r in rows]) @ ev_emb.T  # rows = queries, cols = evidence

    # Hub check (CSLS): lower the score of evidence that is close to everything
    k_q = min(TOP_K, sim.shape[1])
    k_e = min(TOP_K, sim.shape[0])
    q_density = np.sort(sim, axis=1)[:, -k_q:].mean(axis=1)
    e_density = np.sort(sim, axis=0)[-k_e:, :].mean(axis=0)
    csls = 2 * sim - q_density[:, None] - e_density[None, :]

    allowed = sim >= floors[None, :]  # False = too weak to count

    results = []
    for i, req in enumerate(requirements):
        row_ids = [r for r, row in enumerate(rows) if row[0] == i]

        best = None  # ((credit, csls), row, column, level)
        for r in row_ids:
            if not allowed[r].any():
                continue  # nothing passes the floor: skip
            j = int(np.where(allowed[r], csls[r], -np.inf).argmax())
            level, credit = _band(float(sim[r, j]))
            if rows[r][2] and credit > RELATED_CAP:  # related term: cap the credit
                level, credit = "partial", RELATED_CAP
            key = (credit, float(csls[r, j]))
            if best is None or key > best[0]:
                best = (key, r, j, level)

        if best is None:
            # No match is allowed. Remember the closest one only for debugging.
            r = max(row_ids, key=lambda x: sim[x].max())
            j = int(sim[r].argmax())
            results.append(
                _no_match(
                    req["name"],
                    {
                        "evidence": ev_texts[j],
                        "similarity": round(float(sim[r, j]), 4),
                    },
                )
            )
            continue

        (credit, _), r, j, level = best
        results.append(
            {
                "required_skill": req["name"],
                "credit": round(credit, 4),
                "level": level,
                "similarity": round(float(sim[r, j]), 4),
                "matched_evidence": ev_texts[j],
                "evidence_source": evidence[j]["source"],
                "matched_via": rows[r][1],
                "via_related_term": rows[r][2],
                # in the middle band the model is least reliable: a judge should check these later
                "uncertain": level in ("weak", "partial", "good"),
                "closest_rejected": None,
            }
        )

    return results
