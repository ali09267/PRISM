import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))


def validate_job_description(description: str):

    prompt = f"""
You are a job description validator.

Determine whether the following text is a genuine job description
for a real employment role.

Return ONLY one of these two values:

VALID
INVALID

Text:

{description}
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": "You classify whether text is a valid job description.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    result = response.choices[0].message.content.strip()

    return result
