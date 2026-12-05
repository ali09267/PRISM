from services.llm_validation import validate_job_description


def basic_jd_validation(description: str):

    description = description.strip()  # remove leading and trailing whitespace

    if not description:
        return False, "Job description cannot be empty."

    if len(description) < 50:
        return False, "Job description is too short."

    if len(description) > 10000:
        return False, "Job description is too long."

    return True, "Basic validation passed."


def validate_jd(description: str):

    is_basic_valid, message = basic_jd_validation(description)

    if not is_basic_valid:
        return False, message

    ai_result = validate_job_description(description)

    if ai_result == "VALID":
        return True, "Valid job description."

    return False, "The provided text does not appear to be a valid job description."
