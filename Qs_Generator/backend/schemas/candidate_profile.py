from typing import List, Optional

from pydantic import BaseModel, Field, HttpUrl


class Education(BaseModel):
    degree: str
    institution: str
    field_of_study: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None


class Experience(BaseModel):
    job_title: str
    company: str
    duration: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: Optional[str] = None


class Project(BaseModel):
    name: str
    description: Optional[str] = None
    technologies: List[str] = Field(default_factory=list)
    github: Optional[HttpUrl] = None


class CandidateProfile(BaseModel):
    first_name: str
    last_name: str

    headline: Optional[str] = None
    about: Optional[str] = None

    current_status: str

    education: List[Education] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    experience: List[Experience] = Field(default_factory=list)
    projects: List[Project] = Field(default_factory=list)

    github: Optional[HttpUrl] = None
    linkedin: Optional[HttpUrl] = None
