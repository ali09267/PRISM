def exact_skill_matches(
    candidate_skills: list[str], required_skills: list[str]
) -> list[str]:

    matches = []

    for skill in required_skills:
        if (
            skill in candidate_skills
        ):  # if skills mentioned in job description are present in candidate profile, add to matches
            matches.append(skill)

    return matches
