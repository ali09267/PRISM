from fastapi import FastAPI
from schemas.candidate_profile import CandidateProfile
from schemas.job import JobDescription
from schemas.job_extraction import Importance
from services.jd_validation import validate_jd
from services.jd_extraction import extract_job_description
from fastapi.middleware.cors import CORSMiddleware
from services.candidate_normalizer import normalize_candidate

from services.semantic_engine import match_requirements, build_evidence
from services.skill_scoring import summarize_score

from fastapi import HTTPException

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # fine for local testing; restrict this later
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "PRISM Backend is running!"}


@app.post("/candidate")
def create_candidate(candidate: CandidateProfile):
    return {"message": "Candidate received successfully", "candidate": candidate}


@app.post("/job")
def validate_job(job: JobDescription):
    is_valid, message = validate_jd(job.description)
    return {"valid": is_valid, "message": message}


@app.post("/job/extract")
def extract_job(job: JobDescription):
    extraction = extract_job_description(job.description)

    return {"success": True, "data": extraction}


@app.post("/candidate/match")
def match_candidate(candidate: CandidateProfile, job: JobDescription):
    # Step 1: Normalize candidate data
    candidate = normalize_candidate(candidate)

    # Step 2: Extract structured job requirements
    extraction = extract_job_description(job.description)

    # Step 3: Get skills from both inputs
    candidate_skills = candidate.skills
    required_skills = [
        skill.name.strip().lower()
        for skill in extraction.skills
        if skill.importance == Importance.REQUIRED and skill.name.strip()
    ]

    # Step 3: Validate the skill lists
    if not candidate_skills:
        raise HTTPException(
            status_code=400, detail="Candidate must provide at least one skill."
        )

    if not required_skills:
        raise HTTPException(
            status_code=400, detail="Job must specify at least one required skill."
        )
        # Step 4: Match every requirement against all candidate evidence
    requirements = [{"name": s} for s in required_skills]  # aliases come later
    evidence = build_evidence(candidate)
    skill_results = match_requirements(requirements, evidence)

    # Step 5: Final score
    summary = summarize_score(skill_results)

    return {
        "candidate_name": f"{candidate.first_name} {candidate.last_name}",
        "summary": summary,
        "skill_results": skill_results,
        "skills_evaluated": len(required_skills),
    }
