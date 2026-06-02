import openai
import json
import os

openai.api_key = os.getenv("OPENAI_API_KEY")

def generate_l1_questions_with_llm(skills: list[str]) -> list:
    skill_text = "\n".join(skills)

    response = openai.ChatCompletion.create(
        model="gpt-4-turbo-mini",
        temperature=0.2,  # low creativity = safer
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an AI assistant supporting a recruitment screening tool. "
                    "You only generate L1 technical screening questions. "
                    "You do not make hiring decisions."
                )
            },
            {
                "role": "user",
                "content": f"""
Generate L1 technical screening questions based on the skills below.

Rules:
- Questions must be suitable for L1 (fundamental level).
- Do not include trick questions.
- Do not assess soft skills.
- Provide expected answer guidance.

Skills:
{skill_text}

Return JSON:
{{
  "questions": [
    {{
      "skill": "string",
      "question": "string",
      "expected_answer": "string",
      "difficulty": "L1"
    }}
  ]
}}
"""
            }
        ]
    )

    content = response.choices[0].message["content"]
    parsed = json.loads(content)
    return parsed["questions"]
