import re
import spacy
import openai
import json
import os
from dotenv import load_dotenv

load_dotenv("C:/Users/vchin/Documents/secret-folder/.env.txt")
nlp = spacy.load("en_core_web_sm")
openai.api_key = os.getenv("OPEN_API_KEY")

def extract_name(text):
    doc = nlp(text)
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            return ent.text
    return None

def extract_email(text):
    match = re.search(r"[\w\.-]+@[\w\.-]+", text)
    return match.group(0) if match else None

def extract_phone(text):
    match = re.search(r"\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", text)
    return match.group(0) if match else None

def gpt_match_resume_to_job(resume_text, jd_text):
    prompt = f"""
You are an AI that analyzes resumes against job descriptions.

Return a JSON object in the following format ONLY, without extra text:
{{
  "name": string or null,
  "email": string or null,
  "phone": string or null,
  "match_score": number (0-100),
  "categories": {{
    "skills": {{
      "score": number (0-100),
      "matched_keywords": [list of strings],
      "missing_keywords": [list of strings]
    }},
    "experience": {{
      "score": number (0-100),
      "matched_keywords": [list of strings],
      "missing_keywords": [list of strings]
    }},
    "education": {{
      "score": number (0-100),
      "matched_keywords": [list of strings],
      "missing_keywords": [list of strings]
    }}
  }},
  "feedback": {{
    "skills": string,
    "experience": string,
    "education": string
  }}
}}

Resume:
{resume_text}

Job Description:
{jd_text}

Only return valid JSON. No explanations.
"""

    response = openai.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        top_p=1
    )

    gpt_response = response.choices[0].message.content

    try:
        parsed = json.loads(gpt_response)
        return parsed
    except Exception as e:
        print("Error parsing GPT response:", e)
        print("Raw response:\n", gpt_response)
        return None
