from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship

from database import Base


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)

    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)

    current_status = Column(String, nullable=False)

    headline = Column(String, nullable=True)
    about = Column(Text, nullable=True)

    github = Column(String, nullable=True)
    linkedin = Column(String, nullable=True)

    education = relationship(
        "Education", back_populates="candidate", cascade="all, delete-orphan"
    )

    experience = relationship(
        "Experience", back_populates="candidate", cascade="all, delete-orphan"
    )

    projects = relationship(
        "Project", back_populates="candidate", cascade="all, delete-orphan"
    )


class Education(Base):
    __tablename__ = "education"

    id = Column(Integer, primary_key=True, index=True)

    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)

    institution = Column(String, nullable=False)
    degree = Column(String, nullable=False)
    field = Column(String, nullable=False)
    graduation_year = Column(Integer, nullable=True)

    candidate = relationship("Candidate", back_populates="education")


class Experience(Base):
    __tablename__ = "experience"

    id = Column(Integer, primary_key=True, index=True)

    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)

    company = Column(String, nullable=False)
    role = Column(String, nullable=False)
    experience_type = Column(String, nullable=False)

    start_date = Column(String, nullable=False)
    end_date = Column(String, nullable=True)

    description = Column(Text, nullable=False)

    candidate = relationship("Candidate", back_populates="experience")


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)

    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)

    name = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    github = Column(String, nullable=True)

    candidate = relationship("Candidate", back_populates="projects")
