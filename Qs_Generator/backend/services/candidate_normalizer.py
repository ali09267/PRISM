from schemas.candidate_profile import CandidateProfile, Education, Experience, Project


def normalize_text(value: str) -> str:
    """
    Basic text normalization.

    It:
    1. Removes unnecessary spaces from the beginning/end.
    2. Converts text to lowercase.
    3. Replaces repeated whitespace with a single space.
    """

    value = value.strip()
    value = value.lower()
    value = " ".join(value.split())

    return value


def normalize_skills(skills: list[str]) -> list[str]:
    normalized_skills = []

    for skill in skills:
        skill = normalize_text(skill)

        if not skill:
            continue

        if skill not in normalized_skills:
            normalized_skills.append(skill)

    return normalized_skills


def normalize_education(education: Education) -> Education:
    degree = normalize_text(education.degree)
    institution = normalize_text(education.institution)

    field_of_study = (
        normalize_text(education.field_of_study) if education.field_of_study else None
    )

    return Education(
        degree=degree,
        institution=institution,
        field_of_study=field_of_study,
        start_year=education.start_year,
        end_year=education.end_year,
    )


def normalize_experience(experience: Experience) -> Experience:
    job_title = normalize_text(experience.job_title)
    company = normalize_text(experience.company)

    duration = normalize_text(experience.duration) if experience.duration else None

    start_date = (
        normalize_text(experience.start_date) if experience.start_date else None
    )

    end_date = normalize_text(experience.end_date) if experience.end_date else None

    description = (
        normalize_text(experience.description) if experience.description else None
    )

    return Experience(
        job_title=job_title,
        company=company,
        duration=duration,
        start_date=start_date,
        end_date=end_date,
        description=description,
    )


def normalize_projects(projects: list[Project]) -> list[Project]:
    normalized_projects = []

    for project in projects:
        name = normalize_text(project.name)

        description = (
            normalize_text(project.description) if project.description else None
        )

        technologies = normalize_skills(project.technologies)

        github = str(project.github).strip() if project.github else None

        normalized_project = Project(
            name=name,
            description=description,
            technologies=technologies,
            github=github,
        )

        normalized_projects.append(normalized_project)

    return normalized_projects


def normalize_candidate(candidate: CandidateProfile) -> CandidateProfile:
    first_name = normalize_text(candidate.first_name)
    last_name = normalize_text(candidate.last_name)
    current_status = normalize_text(candidate.current_status)

    headline = normalize_text(candidate.headline) if candidate.headline else None

    about = normalize_text(candidate.about) if candidate.about else None

    education = [normalize_education(item) for item in candidate.education]

    skills = normalize_skills(candidate.skills)

    experience = [normalize_experience(item) for item in candidate.experience]

    projects = normalize_projects(candidate.projects)

    github = str(candidate.github).strip() if candidate.github else None

    linkedin = str(candidate.linkedin).strip() if candidate.linkedin else None

    return CandidateProfile(
        first_name=first_name,
        last_name=last_name,
        headline=headline,
        about=about,
        current_status=current_status,
        education=education,
        skills=skills,
        experience=experience,
        projects=projects,
        github=github,
        linkedin=linkedin,
    )
