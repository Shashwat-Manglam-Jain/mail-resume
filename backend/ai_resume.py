"""
ai_resume.py — Generate ATS-optimized resumes from job descriptions using Groq AI.

Reads API key from environment:
    GROQ_API_KEY_1 or GROQ_API_KEY_2
"""

import os
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

_GROQ_KEYS = ("GROQ_API_KEY_1", "GROQ_API_KEY_2")


def _get_groq_key() -> str:
    for n in _GROQ_KEYS:
        v = os.environ.get(n, "")
        if v:
            return v
    return ""


def get_ai_provider() -> Optional[str]:
    if _get_groq_key():
        return "groq"
    return None


SYSTEM_PROMPT = """You are an expert ATS resume optimizer. Given a job description and a candidate's profile, generate a tailored ATS-friendly resume in JSON format.

Rules:
1. Extract the exact keywords, tools, and technologies from the job description
2. Match the candidate's existing skills and experience to the JD requirements
3. Rewrite the summary to mirror the JD language and keywords
4. Select and reorder the most relevant skills to match the JD
5. Rewrite experience bullets to emphasize JD-relevant accomplishments with quantified metrics
6. Include specific tool names, not generic terms (e.g., "PyTorch" not "deep learning framework")
7. Use strong action verbs: Architected, Designed, Implemented, Developed, Built, Deployed, Optimized
8. Every bullet must have a quantified metric (%, $, time saved, users served, requests/sec)
9. Keep the resume truthful — only rearrange and emphasize existing skills/experience, don't fabricate

Output ONLY valid JSON with this exact structure:
{
  "matched_title": "Best matching job title from the JD",
  "summary": "2-3 sentence ATS-optimized professional summary with JD keywords",
  "skills": [
    {"category": "Category Name", "skills": ["Skill1", "Skill2"]}
  ],
  "projects": [
    {
      "name": "Project Name",
      "tech": "Tech1, Tech2, Tech3",
      "bullets": ["Bullet 1 with metrics", "Bullet 2 with metrics"]
    }
  ],
  "experience": [
    {
      "company": "Company Name",
      "location": "Location",
      "bullets": ["ATS-optimized bullet with JD keywords and metrics"]
    }
  ],
  "achievements": ["Achievement 1 with metrics", "Achievement 2"],
  "keywords_matched": ["keyword1", "keyword2"],
  "keywords_missing": ["keyword from JD not in candidate profile"],
  "match_score": 85
}"""


def _build_user_prompt(jd: str, profile: dict, role_data: dict) -> str:
    skills_text = ""
    for s in role_data.get("skills", []):
        cat = s.get("category", "")
        items = s.get("skills", [])
        if cat and items:
            skills_text += f"  {cat}: {', '.join(items)}\n"

    experience_text = ""
    for client in role_data.get("clients", []):
        name = client.get("client_name", "")
        loc = client.get("client_location", "")
        bullets = client.get("bullets", [])
        experience_text += f"\n  {name} ({loc}):\n"
        for b in bullets:
            experience_text += f"    - {b}\n"

    projects_text = ""
    for p in role_data.get("projects", []):
        projects_text += f"\n  {p['name']} ({p['tech']}):\n"
        for b in p.get("bullets", []):
            projects_text += f"    - {b}\n"

    achievements_text = ""
    for a in role_data.get("achievements", []):
        achievements_text += f"  - {a}\n"

    return f"""## Job Description
{jd}

## Candidate Profile
Name: {profile.get('name', 'Candidate')}
Current Title: {role_data.get('title', '')}
Experience: {profile.get('experience_years', '4')}+ years
Education: {profile.get('education', '')}
Location: {profile.get('location', '')}

## Current Skills
{skills_text}

## Work Experience
{experience_text}

## Projects
{projects_text}

## Achievements
{achievements_text}

Generate an ATS-optimized resume tailored to this specific job description. Match as many JD keywords as possible while staying truthful to the candidate's actual experience."""


def _call_groq_with_key(key: str, system: str, user: str) -> dict:
    import httpx
    resp = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        json={
            "model": "openai/gpt-oss-120b",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "max_tokens": 4096,
            "temperature": 0.3,
            "response_format": {"type": "json_object"},
        },
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()
    text = data["choices"][0]["message"]["content"]
    return json.loads(text)


def _call_groq(system: str, user: str) -> dict:
    keys = [os.environ.get(k, "") for k in _GROQ_KEYS if os.environ.get(k, "")]
    last_err = None
    for i, key in enumerate(keys):
        try:
            logger.info("Trying GROQ key %d of %d", i + 1, len(keys))
            return _call_groq_with_key(key, system, user)
        except Exception as e:
            logger.warning("GROQ key %d failed: %s", i + 1, e)
            last_err = e
    raise last_err or ValueError("No Groq API keys available")


def generate_resume_from_jd(
    jd: str,
    profile: dict,
    role_data: dict,
) -> dict:
    if not _get_groq_key():
        raise ValueError("No Groq API key configured. Set GROQ_API_KEY_1 in .env")

    logger.info("Generating resume via Groq")
    user_prompt = _build_user_prompt(jd, profile, role_data)
    return _call_groq(SYSTEM_PROMPT, user_prompt)
