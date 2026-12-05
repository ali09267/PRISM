import json
import os

from groq import BadRequestError, Groq

from prompts.jd_extraction_prompt import SYSTEM_PROMPT
from schemas.job_extraction import JobExtraction
from services.jd_postprocess import clean_extraction, preprocess_jd

# The Groq free plan allows 8000 tokens per minute for this model, counting the input AND the
# maximum output we ask for. If you upgrade your Groq plan, raise TPM_LIMIT to your new limit.
TPM_LIMIT = 8000
SAFETY_MARGIN = 300  # extra room, because our token count below is only an estimate
MAX_OUTPUT_TOKENS = 6000  # never ask for more than this, even when there is room
MIN_OUTPUT_TOKENS = 1500  # below this the answer would almost surely be cut off


def estimate_tokens(text: str) -> int:
    # a token is roughly 4 characters of English text, so this is a quick estimate
    return len(text) // 4 + 1


def extract_job_description(jd_text: str) -> JobExtraction:
    """
    Send a job description to Groq and convert the response
    into PRISM's structured JobExtraction model.
    """

    # preprocess_jd cleans the text but KEEPS the line breaks, so the model can still
    # see which lines are bullets and which are headings (normalize_jd removed them)
    jd_text = preprocess_jd(jd_text)
    api_key = os.getenv("GROQ_API_KEY")  # read the API key from environment variable

    if not api_key:
        raise RuntimeError("GROQ_API_KEY environment variable is not set.")

    client = Groq(api_key=api_key)  # to connect the Groq API using the provided API key

    # the schema (the JSON structure we want back) is also sent to Groq, so it uses input tokens too
    schema = JobExtraction.model_json_schema()

    # estimate how many tokens we send: system prompt + schema + job description
    estimated_input = (
        estimate_tokens(SYSTEM_PROMPT)
        + estimate_tokens(json.dumps(schema))
        + estimate_tokens(jd_text)
    )

    # Groq adds the output limit we request to the input size and compares the total with the
    # per-minute limit. So the output limit must be small enough to fit in what is left
    max_output = min(MAX_OUTPUT_TOKENS, TPM_LIMIT - estimated_input - SAFETY_MARGIN)

    if max_output < MIN_OUTPUT_TOKENS:
        raise RuntimeError(
            "This job description is too long for the current token limit "
            f"(estimated input: {estimated_input} tokens). Shorten the text or upgrade the Groq plan."
        )

    print(f"ESTIMATED INPUT TOKENS: {estimated_input}, MAX OUTPUT TOKENS: {max_output}")

    try:
        # to send a request to the Groq API with the job description and system prompt
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            # messages parameter is a list of messages that will be sent to the model. The first message is a system message that contains the SYSTEM_PROMPT, which provides instructions to the model on how to extract information from the job description. The second message is a user message that contains the actual job description text (jd_text) that needs to be processed.
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": jd_text,
                },
            ],
            # response_format forces the model to answer in JSON that follows our JobExtraction schema
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "job_extraction",
                    "schema": schema,
                    "strict": True,
                },
            },
            temperature=0,  # 0 means the model gives the same answer every time (no randomness)
            # the maximum number of tokens (roughly word pieces) the model is allowed to write back
            max_completion_tokens=max_output,
            # this model "thinks" before answering, and thinking also uses tokens.
            # "low" keeps the thinking short, which is enough for simple extraction
            reasoning_effort="low",
        )
    except BadRequestError as exc:
        # this error means the answer was cut off before the JSON was complete
        if "max completion tokens" in str(exc):
            raise RuntimeError(
                "The extraction output was too long for the available token limit. "
                "Try a shorter job description or upgrade the Groq plan."
            ) from exc
        raise

    # shows how many tokens the request really used. Compare it with the estimate above
    print("TOKEN USAGE:", response.usage)

    # response variable will contain the model's response, which is expected to be a JSON string representing the extracted job information. The code then attempts to parse this JSON string and validate it against the JobExtraction model defined in the schemas.job_extraction module. If the response is empty, invalid JSON, or does not match the expected schema, appropriate exceptions are raised.
    content = response.choices[0].message.content

    if not content:
        raise RuntimeError("Groq returned an empty response.")

    try:  # to try to parse the content of the response as JSON. If the content is not valid JSON, it raises a RuntimeError with a message indicating that Groq returned invalid JSON.
        extracted_data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Groq returned invalid JSON.") from exc

    try:
        # turn the plain dictionary into a JobExtraction object and check every field type
        extraction = JobExtraction.model_validate(extracted_data)
    except Exception as exc:
        raise RuntimeError(
            "Groq returned JSON that does not match the PRISM extraction schema."
        ) from exc

    # clean_extraction double-checks the model's work: it removes items whose quote (evidence)
    # is not really in the job description, merges duplicate skills, and fixes wrong "mentioned" labels.
    # It also gives back a list of warnings that describe everything it changed
    cleaned, warnings = clean_extraction(extraction, jd_text)

    if warnings:
        print("EXTRACTION WARNINGS:")
        for warning in warnings:
            print(" -", warning)

    return cleaned
