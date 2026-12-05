from enum import Enum

from pydantic import BaseModel, ConfigDict
from typing import Literal


class Importance(str, Enum):
    REQUIRED = "required"
    PREFERRED = "preferred"
    OPTIONAL = "optional"
    MENTIONED = "mentioned"


class SkillCategory(str, Enum):
    TECHNICAL = (
        "technical"  # hard competencies: programming, engineering, analysis methods
    )
    TOOL = "tool"  # named software, platforms, instruments
    DOMAIN = "domain"  # field knowledge: regulations, standards, industry practice
    SOFT = (
        "soft"  # interpersonal, communication, leadership, management, teamwork, etc.
    )


class DegreeLevel(str, Enum):
    HIGH_SCHOOL = "high_school"
    DIPLOMA = "diploma"
    BACHELORS = "bachelors"
    MASTERS = "masters"
    DOCTORATE = "doctorate"
    OTHER = "other"


class ExtractedSkill(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    category: SkillCategory
    importance: Importance
    # Examples given with "such as / e.g. / including" go here, not into separate skills.
    examples: list[str]
    evidence: str


class EducationRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    degree_levels: list[str]
    fields: list[str]
    equivalent_experience_accepted: bool
    importance: Importance
    evidence: str


class ExperienceRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # "3-5 years" -> 3 / 5, "5+ years" -> 5 / None, "up to 2 years" -> None / 2
    min_years: float | None
    max_years: float | None
    description: str
    importance: Importance
    evidence: str


class Responsibility(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str
    evidence: str


class AdditionalRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str
    requirement: str
    importance: Importance
    evidence: str


class JobExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_title: str | None
    company: str | None
    department: str | None
    work_mode: Literal["remote", "onsite", "hybrid"] | None
    seniority: (
        Literal["intern", "junior", "mid", "senior", "lead", "manager", "executive"]
        | None
    )
    employment_type: (
        Literal[
            "full_time", "part_time", "contract", "internship", "freelance", "temporary"
        ]
        | None
    )
    location: str | None
    work_schedule: str | None
    skills: list[ExtractedSkill]
    education: list[EducationRequirement]
    experience: list[ExperienceRequirement]
    responsibilities: list[Responsibility]
    additional_requirements: list[AdditionalRequirement]
