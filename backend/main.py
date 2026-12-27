"""
main.py — FastAPI application for the Email Resume Bulk Sender.

Auth (public — no token required):
    GET  /auth/status                   — check if auth is enabled
    POST /auth/login                    — login with password, returns JWT tokens
    POST /auth/refresh                  — refresh access token

Profile:
    GET  /profile                       — user profile from DB / .env
    PUT  /profile                       — update user profile

Roles (Resume Builder):
    GET  /roles                         — list all active roles
    GET  /roles/{key}                   — full role detail
    POST /roles                         — create a new role
    PUT  /roles/{key}                   — update role fields
    DELETE /roles/{key}                 — delete a role
    GET  /roles/{key}/skills            — categorized skills
    PUT  /roles/{key}/skills            — replace skill categories
    PUT  /roles/{key}/experience        — replace client experience
    PUT  /roles/{key}/achievements      — replace achievements
    PUT  /roles/{key}/focus             — replace focus areas

Mail Queue:
    GET  /records                       — list all queued records
    POST /records                       — add a record (validates email)
    PUT  /records/{id}                  — update a record
    DELETE /records/{id}                — delete a record
    DELETE /records                     — clear all records
    PATCH /records/{id}/cc              — update CC emails
    POST /records/{id}/send             — send one email
    POST /send-all                      — send all queued emails
    POST /send-direct                   — send email directly (no queue)
    POST /message-preview               — preview email subject + body
    POST /validate-email                — validate an email address

Resumes:
    GET  /resume/{key}/pdf              — download PDF resume
    GET  /resume/{key}/latex            — download LaTeX source
    POST /resume/compile-latex          — compile raw LaTeX to PDF
    GET  /resumes/download-all          — download all resumes as ZIP
    POST /resumes/generate              — regenerate all cached PDFs
    GET  /resumes/status                — check resume cache status

AI Resume (JD-based):
    POST /generate-jd-resume            — generate ATS resume from job description
    POST /generate-jd-resume/pdf        — download PDF with 100% ATS keyword match
    GET  /ai-status                     — check if Groq API key is configured
"""

import os
import ssl
import smtplib
import logging
import time
from io import BytesIO
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Tuple
import mimetypes

from dotenv import load_dotenv
load_dotenv()

from fastapi import BackgroundTasks, FastAPI, Body, Depends, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine, NeonSessionLocal
from models import Record
from neon_models import (
    Profile as ProfileModel, Role, RoleSkill,
    RoleExperience, RoleAchievement, RoleFocusArea,
)
from email_checker import validate_email_full
from ai_resume import generate_resume_from_jd, get_ai_provider
from auth import AuthMiddleware, create_tokens, refresh_access_token, auth_enabled
from resume_templates import (
    get_template,
    list_templates,
    generate_pdf_resume,
    make_latex_resume,
)
from message_templates import (
    get_message_template, get_email_title, get_role_domain, get_role_summary,
    ACTIVE_ROLE_KEYS, STYLE_OPTIONS,
)

logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)

IS_VERCEL = os.environ.get("VERCEL") == "1"

if IS_VERCEL:
    RESUME_DIR = Path("/tmp/generated_resumes")
else:
    RESUME_DIR = Path(__file__).parent / "generated_resumes"
RESUME_DIR.mkdir(parents=True, exist_ok=True)

from contextlib import asynccontextmanager

def _warm_cache():
    """Preload profile and active role templates into cache."""
    try:
        _get_profile()
    except Exception:
        pass
    ndb = _neon_db_session()
    if ndb:
        try:
            for key in ACTIVE_ROLE_KEYS:
                try:
                    t = get_template(key, db=ndb)
                    if t:
                        _cache_set(f"template:{key}", t)
                except Exception:
                    pass
        finally:
            ndb.close()
    logger.info("Cache warmed: profile + %d role templates", len(ACTIVE_ROLE_KEYS))

@asynccontextmanager
async def lifespan(application):
    if not IS_VERCEL:
        import threading
        threading.Thread(target=_generate_all_resumes, daemon=True).start()
        threading.Thread(target=_warm_cache, daemon=True).start()
    yield

app = FastAPI(
    title="Email Resume Bulk Sender",
    description="Queue HR emails, auto-generate role-specific resumes, "
                "and bulk-send with one click.",
    lifespan=lifespan,
)

_origins = ["http://localhost:3000"]
_frontend_urls = os.getenv("FRONTEND_URL", "")
for _url in _frontend_urls.split(","):
    _url = _url.strip()
    if _url:
        _origins.append(_url)

_use_wildcard = IS_VERCEL and len(_origins) == 1
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if _use_wildcard else _origins,
    allow_credentials=not _use_wildcard,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(AuthMiddleware)


# ── Auth endpoints (public) ──────────────────────────────────────────────

class LoginRequest(BaseModel):
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

@app.get("/auth/status")
def auth_status():
    return {"auth_required": auth_enabled()}

@app.post("/auth/login")
def login(body: LoginRequest):
    return create_tokens(body.password)

@app.post("/auth/refresh")
def refresh(body: RefreshRequest):
    return refresh_access_token(body.refresh_token)


# ── Pydantic schemas ──────────────────────────────────────────────────────

class RecordCreate(BaseModel):
    to_email: EmailStr
    cc_emails: str = ""
    hr_name: str = ""
    company_name: str = ""
    role_key: str = ""
    experience_years: int = 4
    custom_subject: str = ""
    custom_body: str = ""


class RecordOut(BaseModel):
    id: int
    to_email: str
    cc_emails: str
    hr_name: str
    company_name: str
    role_key: str
    experience_years: int = 4
    custom_subject: str
    custom_body: str
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class SendResult(BaseModel):
    sent: int
    failed: int
    errors: list[dict]


class ValidateEmailRequest(BaseModel):
    email: str
    skip_smtp: bool = False


class CompileLatexRequest(BaseModel):
    latex: str
    filename: str = "resume.pdf"


class UpdateCCRequest(BaseModel):
    cc_emails: str = ""


class JDResumeRequest(BaseModel):
    job_description: str
    experience_years: int = 4


# ── Cache (file-backed for instant loads across restarts) ────────────────
import json as _json

_cache: dict = {}
_CACHE_TTL = 300  # 5 minutes in-memory
_CACHE_FILE = Path(__file__).parent / ".cache.json"

def _load_file_cache():
    """Load persisted cache from disk on startup."""
    if _CACHE_FILE.exists():
        try:
            data = _json.loads(_CACHE_FILE.read_text())
            for k, v in data.items():
                _cache[k] = (v, time.time())
        except Exception:
            pass

def _save_file_cache():
    """Persist current cache to disk."""
    try:
        data = {k: v[0] for k, v in _cache.items()}
        _CACHE_FILE.write_text(_json.dumps(data))
    except Exception:
        pass

_load_file_cache()

def _cache_get(key: str):
    entry = _cache.get(key)
    if entry and time.time() - entry[1] < _CACHE_TTL:
        return entry[0]
    return None

def _cache_get_stale(key: str):
    """Return cached value even if expired (for instant serving while refreshing)."""
    entry = _cache.get(key)
    return entry[0] if entry else None

def _cache_set(key: str, value):
    _cache[key] = (value, time.time())
    _save_file_cache()

def _cache_clear():
    _cache.clear()
    try:
        _CACHE_FILE.unlink(missing_ok=True)
    except Exception:
        pass


# ── Helpers ───────────────────────────────────────────────────────────────

def _get_profile() -> dict:
    cached = _cache_get("profile")
    if cached:
        return cached
    stale = _cache_get_stale("profile")
    if stale:
        import threading
        threading.Thread(target=_refresh_profile, daemon=True).start()
        return stale
    _refresh_profile()
    return _cache_get_stale("profile") or _env_profile()

def _env_profile() -> dict:
    return {
        "name": os.getenv("YOUR_NAME", ""),
        "email": os.getenv("YOUR_EMAIL", ""),
        "phone": os.getenv("YOUR_PHONE", ""),
        "location": os.getenv("YOUR_LOCATION", ""),
        "linkedin": os.getenv("YOUR_LINKEDIN", ""),
        "github": os.getenv("YOUR_GITHUB", ""),
        "portfolio": os.getenv("YOUR_PORTFOLIO", ""),
        "education": os.getenv("YOUR_EDUCATION", ""),
        "graduation_year": os.getenv("YOUR_GRADUATION_YEAR", ""),
        "company_1_name": os.getenv("COMPANY_1_NAME", ""),
        "company_1_role": os.getenv("COMPANY_1_ROLE", ""),
        "company_1_location": os.getenv("COMPANY_1_LOCATION", ""),
        "company_1_duration": os.getenv("COMPANY_1_DURATION", ""),
        "company_2_name": os.getenv("COMPANY_2_NAME", ""),
        "company_2_role": os.getenv("COMPANY_2_ROLE", ""),
        "company_2_location": os.getenv("COMPANY_2_LOCATION", ""),
        "company_2_duration": os.getenv("COMPANY_2_DURATION", ""),
        "experience_years": os.getenv("YOUR_EXPERIENCE_YEARS", "4+"),
    }

def _refresh_profile():
    env_profile = _env_profile()
    if NeonSessionLocal:
        try:
            ndb = NeonSessionLocal()
            try:
                row = ndb.query(ProfileModel).first()
                if row:
                    db_profile = {}
                    for field in env_profile:
                        val = getattr(row, field, "")
                        db_profile[field] = val if val else env_profile[field]
                    _cache_set("profile", db_profile)
                    return
            finally:
                ndb.close()
        except Exception:
            pass
    _cache_set("profile", env_profile)


def _get_smtp_settings() -> tuple:
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "465"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM", user)
    if not host or not user or not password:
        raise HTTPException(
            status_code=500,
            detail="SMTP not configured. Set SMTP_HOST, SMTP_USER, "
                   "SMTP_PASSWORD in .env",
        )
    return host, port, user, password, sender


def _neon_db_session():
    if NeonSessionLocal:
        return NeonSessionLocal()
    return None


def _get_cached_template(role_key: str):
    """Get template from cache (fresh or stale) or Neon DB, with graceful fallback."""
    if not role_key:
        return None
    t = _cache_get(f"template:{role_key}") or _cache_get_stale(f"template:{role_key}")
    if t:
        return t
    try:
        ndb = _neon_db_session()
        if not ndb:
            return None
        try:
            t = get_template(role_key, db=ndb)
            if t:
                _cache_set(f"template:{role_key}", t)
            return t
        finally:
            ndb.close()
    except Exception:
        return None


def _get_role_title(role_key: str) -> str:
    if not role_key:
        return "Professional"
    template = _get_cached_template(role_key)
    if template:
        return template["title"]
    return role_key.replace("_", " ").title()


def _get_top_skills(role_key: str, count: int = 5) -> str:
    if not role_key:
        return "modern technologies and tools"
    template = _get_cached_template(role_key)
    if template:
        all_skills = [s for vals in template["skills"].values() for s in vals]
        return ", ".join(all_skills[:count])
    return "modern technologies and tools"


def _get_skill_highlights(role_key: str, experience_years: int = 4) -> str:
    """Generate skill highlights in 'Skill: X+ years' format."""
    if not role_key:
        return ""
    template = _get_cached_template(role_key)
    if not template or not template.get("skills"):
        return ""
    all_skills = []
    for cat, skills in template["skills"].items():
        if skills and cat.lower() != "tools":
            all_skills.extend(skills[:2])
    top = list(dict.fromkeys(all_skills))[:6]
    secondary_years = max(1, experience_years - 2)
    lines = [f"Total Experience: {experience_years}+ years"]
    for i, skill in enumerate(top):
        yrs = experience_years if i < 3 else secondary_years
        lines.append(f"{skill}: {yrs}+ years")
    return "\n\n".join(lines)


def _get_category_highlights(role_key: str) -> str:
    """Generate skill highlights in 'Category: skill1, skill2' format (Mohit style)."""
    if not role_key:
        return ""
    template = _get_cached_template(role_key)
    if not template or not template.get("skills"):
        return ""
    lines = []
    for cat, skills in template["skills"].items():
        if skills and cat.lower() != "tools":
            lines.append("{}: {}".format(cat, ", ".join(skills[:4])))
    return "\n".join(lines)


def _compose_message(hr_name: str, company_name: str,
                     role_key: str, custom_subject: str = "",
                     custom_body: str = "",
                     experience_years: int = 4,
                     template_style: str = "",
                     channel: str = "email") -> Tuple[str, str]:
    if custom_subject and custom_body:
        return custom_subject, custom_body

    profile = _get_profile()
    at_company = f" at {company_name}" if company_name.strip() else ""
    hr_clean = hr_name.strip()
    greeting = f"Hi {hr_clean}," if hr_clean else "Hey there,"

    top_skills = _get_top_skills(role_key)
    top_skills_list = [s.strip() for s in top_skills.split(",")]
    top_skills_short = ", ".join(top_skills_list[:3])

    role_title = get_email_title(role_key, _get_role_title(role_key))
    replacements = {
        "greeting": greeting,
        "at_company": at_company,
        "role_title": role_title,
        "role_domain": get_role_domain(role_key),
        "role_summary": get_role_summary(role_key),
        "your_role_title": f"Senior {role_title}" if role_title else "Senior Software Engineer",
        "top_skills": top_skills,
        "top_skills_short": top_skills_short,
        "skill_highlights": _get_skill_highlights(role_key, experience_years),
        "category_highlights": _get_category_highlights(role_key),
        "your_name": profile["name"] or "Applicant",
        "your_email": profile["email"] or "",
        "your_phone": profile["phone"] or "",
        "experience_years": str(experience_years),
    }

    tmpl = get_message_template(style=template_style)
    subject = custom_subject if custom_subject else tmpl["subject"].format(**replacements)
    body = custom_body if custom_body else tmpl["body"].format(**replacements)
    return subject, body


def _parse_cc_emails(cc_string: str) -> List[str]:
    if not cc_string or not cc_string.strip():
        return []
    return [e.strip().lower() for e in cc_string.split(",") if e.strip()]


def _validate_and_filter_cc(cc_list: List[str], from_email: str) -> Tuple[List[str], List[dict]]:
    valid = []
    skipped = []
    for cc in cc_list:
        result = validate_email_full(cc, from_email, skip_smtp=True)
        if result["valid"]:
            valid.append(cc)
        else:
            skipped.append({"email": cc, "reason": result["reason"]})
    return valid, skipped


def _generate_all_resumes():
    profile = _get_profile()
    ndb = _neon_db_session()
    if not ndb:
        logger.warning("Neon DB not configured — skipping resume generation")
        return 0
    try:
        roles = list_templates(db=ndb)
        count = 0
        for t in roles:
            key = t["key"]
            pdf_path = RESUME_DIR / f"{key}.pdf"
            try:
                pdf_bytes = generate_pdf_resume(key, profile, db=ndb)
                pdf_path.write_bytes(pdf_bytes)
                count += 1
            except Exception as exc:
                logger.warning("Failed to generate resume for %s: %s", key, exc)
    finally:
        ndb.close()
    logger.info("Generated %d resume PDFs in %s", count, RESUME_DIR)
    return count


def _get_resume_for_send(role_key: str, experience_years: int = 4) -> bytes:
    """Generate a fresh PDF with the given experience_years (no caching)."""
    custom_path = os.getenv("CUSTOM_RESUME_PATH", "").strip()
    if custom_path:
        p = Path(custom_path)
        if p.exists():
            return p.read_bytes()
    profile = _get_profile()
    ndb = _neon_db_session()
    try:
        return generate_pdf_resume(role_key, profile, db=ndb,
                                   experience_years=experience_years)
    except Exception:
        pass
    finally:
        if ndb:
            ndb.close()
    cached_tmpl = _get_cached_template(role_key)
    if cached_tmpl:
        return generate_pdf_resume(role_key, profile, db=None,
                                   experience_years=experience_years,
                                   template=cached_tmpl)
    raise ValueError(f"Cannot generate resume: DB unreachable and no cached template for {role_key}")




def _is_skill_line(line: str) -> bool:
    """Check if a line looks like 'Skill: X+ years' or 'Category: skill1, skill2'."""
    if ":" not in line or line.endswith(":"):
        return False
    skip = ("Hi", "Hello", "Dear", "Hey", "I ", "With", "Please", "Looking",
            "Resume", "Thanks", "Best", "Regards", "I'", "My ", "Thank",
            "Key ", "Quick", "Here ")
    return not any(line.startswith(w) for w in skip)


def _linkify(text: str) -> str:
    """Turn phone numbers and emails into clickable links."""
    import re
    text = re.sub(
        r'(\+?\d[\d\s\-]{8,}\d)',
        lambda m: f'<a href="tel:{m.group(1).replace(" ","")}" '
                  f'style="color:#1a73e8;text-decoration:none">{m.group(1)}</a>',
        text)
    text = re.sub(
        r'([\w.+-]+@[\w-]+\.[\w.-]+)',
        lambda m: f'<a href="mailto:{m.group(1)}" '
                  f'style="color:#1a73e8;text-decoration:none">{m.group(1)}</a>',
        text)
    return text


def _plain_to_html(body: str) -> str:
    """Convert plain-text email body to professional HTML using MJML."""
    import html as _html
    from mjml import mjml_to_html

    lines = body.split("\n")
    sections = []
    skill_buf = []
    in_signature = False

    def _flush_skills():
        if not skill_buf:
            return
        items = []
        for label, value in skill_buf:
            items.append(
                f'<li style="margin-bottom:8px">'
                f'<b>{label}:</b> {value}</li>')
        sections.append(
            '<mj-text font-size="14px" color="#222" line-height="1.8" '
            'padding="0 25px 0 25px">'
            '<ul style="list-style-type:disc;padding-left:20px;margin:6px 0">'
            + "\n".join(items)
            + '</ul></mj-text>')
        skill_buf.clear()

    for i, line in enumerate(lines):
        escaped = _html.escape(line)
        stripped = line.strip()

        if _is_skill_line(line) and not in_signature:
            parts = escaped.split(":", 1)
            label = parts[0].strip()
            value = parts[1].strip() if len(parts) > 1 else ""
            skill_buf.append((label, value))
            continue

        _flush_skills()

        if stripped in ("Regards,", "Best regards,"):
            in_signature = True
            sections.append(
                f'<mj-text font-size="14px" color="#222" '
                f'padding="1px 25px 1px 25px">{escaped}</mj-text>')
        elif in_signature and not stripped:
            continue
        elif in_signature:
            linked = _linkify(escaped)
            prev_stripped = lines[i - 1].strip() if i > 0 else ""
            if prev_stripped in ("Regards,", "Best regards,", ""):
                sections.append(
                    f'<mj-text font-size="14px" font-weight="bold" '
                    f'color="#111" padding="1px 25px 1px 25px">'
                    f'{linked}</mj-text>')
            elif "|" in stripped or "@" in stripped or "+" in stripped:
                sections.append(
                    f'<mj-text font-size="13px" color="#555" '
                    f'padding="0 25px 0 25px">{linked}</mj-text>')
            else:
                sections.append(
                    f'<mj-text font-size="13px" color="#444" '
                    f'padding="0 25px 0 25px">{linked}</mj-text>')
        elif not stripped:
            sections.append(
                '<mj-text font-size="1px" padding="6px 25px 6px 25px">'
                '&nbsp;</mj-text>')
        elif any(stripped.startswith(w) for w in
                 ("Key Highlights", "Here is a quick")):
            sections.append(
                f'<mj-text font-size="14px" font-weight="bold" '
                f'color="#111" padding="4px 25px 4px 25px">'
                f'{escaped}</mj-text>')
        else:
            sections.append(
                f'<mj-text font-size="14px" color="#222" '
                f'line-height="1.6" padding="1px 25px 1px 25px">'
                f'{escaped}</mj-text>')

    _flush_skills()

    mjml_src = (
        '<mjml>'
        '<mj-body background-color="#ffffff" width="680px">'
        '<mj-section padding="10px 0" full-width="full-width">'
        '<mj-column>'
        + "\n".join(sections)
        + '</mj-column>'
        '</mj-section>'
        '</mj-body>'
        '</mjml>'
    )

    result = mjml_to_html(mjml_src)
    return result.html


def _send_email(to_email: str, subject: str, body: str,
                pdf_bytes: bytes, pdf_filename: str,
                cc_emails: Optional[List[str]] = None):
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    from email.mime.base import MIMEBase
    from email import encoders

    host, port, user, password, sender = _get_smtp_settings()

    msg = MIMEMultipart("mixed")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email
    if cc_emails:
        msg["Cc"] = ", ".join(cc_emails)

    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(body, "plain", "utf-8"))
    alt.attach(MIMEText(_plain_to_html(body), "html", "utf-8"))
    msg.attach(alt)

    mime_type, _ = mimetypes.guess_type(pdf_filename)
    if mime_type:
        maintype, subtype = mime_type.split("/", 1)
    else:
        maintype, subtype = "application", "octet-stream"
    attachment = MIMEBase(maintype, subtype)
    attachment.set_payload(pdf_bytes)
    encoders.encode_base64(attachment)
    attachment.add_header("Content-Disposition", "attachment", filename=pdf_filename)
    msg.attach(attachment)

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, port, context=context, timeout=30) as server:
        server.login(user, password)
        all_recipients = [to_email] + (cc_emails or [])
        server.sendmail(sender, all_recipients, msg.as_string())



def _send_single_record(record: Record, db: Session) -> dict:
    profile = _get_profile()
    from_email = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", ""))

    to_result = validate_email_full(record.to_email, from_email, skip_smtp=True)
    if not to_result["valid"]:
        return {
            "id": record.id,
            "status": "failed",
            "error": f"TO validation failed: {to_result['reason']}",
        }

    cc_list = _parse_cc_emails(record.cc_emails)
    valid_cc, skipped_cc = _validate_and_filter_cc(cc_list, from_email)

    exp_years = getattr(record, "experience_years", 4) or 4

    subject, body = _compose_message(
        record.hr_name,
        record.company_name,
        record.role_key,
        record.custom_subject,
        record.custom_body,
        experience_years=exp_years,
        template_style="",
    )

    try:
        pdf_bytes = _get_resume_for_send(record.role_key, exp_years)
    except Exception as exc:
        return {
            "id": record.id,
            "status": "failed",
            "error": f"Resume generation failed for '{record.role_key}': {exc}",
        }

    name_slug = (profile.get("name") or "Resume").replace(" ", "_")
    custom_resume_path = os.getenv("CUSTOM_RESUME_PATH", "").strip()
    if custom_resume_path and Path(custom_resume_path).exists():
        pdf_filename = f"{name_slug}_Resume.pdf"
    else:
        role_slug = _get_role_title(record.role_key).replace(" ", "_")
        pdf_filename = f"{name_slug}_{role_slug}_Resume.pdf"

    try:
        _send_email(record.to_email, subject, body, pdf_bytes, pdf_filename,
                    cc_emails=valid_cc)
    except Exception as exc:
        return {
            "id": record.id,
            "status": "failed",
            "error": str(exc),
            "skipped_cc": skipped_cc,
        }

    db.delete(record)
    return {
        "id": record.id,
        "status": "sent",
        "cc_sent": valid_cc,
        "skipped_cc": skipped_cc,
    }


def _get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _get_neon_db():
    if not NeonSessionLocal:
        raise HTTPException(status_code=500, detail="Neon DB not configured")
    db = NeonSessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── API Endpoints ─────────────────────────────────────────────────────────

@app.get("/profile")
def get_profile():
    return _get_profile()


@app.put("/profile")
def update_profile(data: dict = Body(...), neon_db: Session = Depends(_get_neon_db)):
    row = neon_db.query(ProfileModel).first()
    if not row:
        row = ProfileModel()
        neon_db.add(row)
    allowed = {
        "name", "email", "phone", "location", "linkedin", "github",
        "portfolio", "education", "graduation_year", "experience_years",
        "company_1_name", "company_1_role", "company_1_location", "company_1_duration",
        "company_2_name", "company_2_role", "company_2_location", "company_2_duration",
    }
    for k, v in data.items():
        if k in allowed:
            setattr(row, k, v or "")
    neon_db.commit()
    neon_db.refresh(row)
    _cache_clear()
    return _get_profile()


def _refresh_roles_cache():
    """Fetch roles from Neon and update cache + file. Runs in background thread."""
    if not NeonSessionLocal:
        return
    try:
        db = NeonSessionLocal()
        try:
            roles = list_templates(db=db)
            _cache_set("roles:all", roles)
            active = [r for r in roles if r["key"] in ACTIVE_ROLE_KEYS]
            _cache_set("roles:active", active)
            for key in ACTIVE_ROLE_KEYS:
                if not _cache_get(f"template:{key}"):
                    t = get_template(key, db=db)
                    if t:
                        _cache_set(f"template:{key}", t)
            logger.info("Roles cache refreshed: %d active roles", len(active))
        finally:
            db.close()
    except Exception as exc:
        logger.warning("Background roles refresh failed: %s", exc)

@app.get("/roles")
def get_roles(all: bool = False):
    cache_key = "roles:all" if all else "roles:active"
    fresh = _cache_get(cache_key)
    if fresh:
        return fresh
    stale = _cache_get_stale(cache_key)
    if stale:
        import threading
        threading.Thread(target=_refresh_roles_cache, daemon=True).start()
        return stale
    if not NeonSessionLocal:
        return []
    _refresh_roles_cache()
    return _cache_get_stale(cache_key) or []


@app.post("/message-preview")
def message_preview(data: dict = Body(...)):
    role_key = data.get("role_key", "")
    hr_name = data.get("hr_name", "")
    company_name = data.get("company_name", "")
    experience_years = data.get("experience_years", 4)
    template_style = data.get("template_style", "")

    profile = _get_profile()

    template = None
    if role_key:
        template = _cache_get(f"template:{role_key}") or _cache_get_stale(f"template:{role_key}")
        if not template:
            try:
                ndb = _neon_db_session()
                if ndb:
                    try:
                        template = get_template(role_key, db=ndb)
                        if template:
                            _cache_set(f"template:{role_key}", template)
                    finally:
                        ndb.close()
            except Exception:
                pass

    if template:
        db_title = template["title"]
    elif role_key:
        db_title = role_key.replace("_", " ").title()
    else:
        db_title = "Professional"
    title = get_email_title(role_key, db_title)

    if template and template.get("skills"):
        all_skills = [s for vals in template["skills"].values() for s in vals]
        top_skills = ", ".join(all_skills[:5])
        flat = []
        cat_lines = []
        for cat, skills in template["skills"].items():
            if skills and cat.lower() != "tools":
                flat.extend(skills[:2])
                cat_lines.append("{}: {}".format(cat, ", ".join(skills[:4])))
        top = list(dict.fromkeys(flat))[:6]
        secondary_years = max(1, experience_years - 2)
        highlight_lines = [f"Total Experience: {experience_years}+ years"]
        for i, skill in enumerate(top):
            yrs = experience_years if i < 3 else secondary_years
            highlight_lines.append(f"{skill}: {yrs}+ years")
        skill_highlights = "\n\n".join(highlight_lines)
        category_highlights = "\n".join(cat_lines)
    else:
        top_skills = "modern technologies and tools"
        skill_highlights = ""
        category_highlights = ""

    at_company = f" at {company_name}" if company_name.strip() else ""
    hr_clean = hr_name.strip()
    greeting = f"Hi {hr_clean}," if hr_clean else "Hey there,"
    top_skills_list = [s.strip() for s in top_skills.split(",")]
    top_skills_short = ", ".join(top_skills_list[:3])

    replacements = {
        "greeting": greeting,
        "at_company": at_company,
        "role_title": title,
        "role_domain": get_role_domain(role_key),
        "role_summary": get_role_summary(role_key),
        "your_role_title": f"Senior {title}" if title else "Senior Software Engineer",
        "top_skills": top_skills,
        "top_skills_short": top_skills_short,
        "skill_highlights": skill_highlights,
        "category_highlights": category_highlights,
        "your_name": profile["name"] or "Applicant",
        "your_email": profile["email"] or "",
        "your_phone": profile["phone"] or "",
        "experience_years": str(experience_years),
    }

    tmpl = get_message_template(style=template_style)

    return {
        "subject": tmpl["subject"].format(**replacements),
        "body": tmpl["body"].format(**replacements),
    }


@app.get("/template-styles")
def get_template_styles():
    return STYLE_OPTIONS


@app.get("/roles/{role_key}")
def get_role_detail(role_key: str, neon_db: Session = Depends(_get_neon_db)):
    template = get_template(role_key, db=neon_db)
    if not template:
        raise HTTPException(status_code=404, detail="Role not found")
    return template


@app.post("/roles")
def create_role(data: dict = Body(...), neon_db: Session = Depends(_get_neon_db)):
    key = data.get("key", "").strip().lower().replace(" ", "_").replace("-", "_")
    if not key:
        raise HTTPException(status_code=422, detail="Role key is required")
    existing = neon_db.query(Role).filter(Role.key == key).first()
    if existing:
        raise HTTPException(status_code=409, detail="Role key already exists")
    max_order = neon_db.query(Role.sort_order).order_by(Role.sort_order.desc()).first()
    role = Role(
        key=key,
        title=data.get("title", key.replace("_", " ").title()),
        previous_title=data.get("previous_title", ""),
        summary=data.get("summary", ""),
        coursework=data.get("coursework", ""),
        sort_order=(max_order[0] + 1) if max_order else 0,
    )
    neon_db.add(role)
    neon_db.commit()
    return get_template(key, db=neon_db)


@app.put("/roles/{role_key}")
def update_role(role_key: str, data: dict = Body(...), neon_db: Session = Depends(_get_neon_db)):
    role = neon_db.query(Role).filter(Role.key == role_key).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    for field in ("title", "previous_title", "summary", "coursework"):
        if field in data:
            setattr(role, field, data[field])
    neon_db.commit()
    return get_template(role_key, db=neon_db)


@app.delete("/roles/{role_key}")
def delete_role(role_key: str, neon_db: Session = Depends(_get_neon_db)):
    role = neon_db.query(Role).filter(Role.key == role_key).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    neon_db.delete(role)
    neon_db.commit()
    return {"detail": f"Role '{role_key}' deleted"}


@app.get("/roles/{role_key}/skills")
def get_role_skills(role_key: str, neon_db: Session = Depends(_get_neon_db)):
    template = get_template(role_key, db=neon_db)
    if not template:
        raise HTTPException(status_code=404, detail="Role not found")
    return [
        {"category": cat, "skills": skills}
        for cat, skills in template["skills"].items()
    ]


@app.put("/roles/{role_key}/skills")
def update_role_skills(role_key: str, data: list = Body(...), neon_db: Session = Depends(_get_neon_db)):
    role = neon_db.query(Role).filter(Role.key == role_key).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    neon_db.query(RoleSkill).filter(RoleSkill.role_id == role.id).delete()
    for i, item in enumerate(data):
        neon_db.add(RoleSkill(
            role_id=role.id,
            category=item.get("category", ""),
            skills=item.get("skills", []),
            sort_order=i,
        ))
    neon_db.commit()
    return get_template(role_key, db=neon_db)["skills"]



@app.put("/roles/{role_key}/experience")
def update_role_experience(role_key: str, data: list = Body(...),
                           neon_db: Session = Depends(_get_neon_db)):
    role = neon_db.query(Role).filter(Role.key == role_key).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    neon_db.query(RoleExperience).filter(RoleExperience.role_id == role.id).delete()
    for i, item in enumerate(data):
        neon_db.add(RoleExperience(
            role_id=role.id,
            position_index=item.get("position_index", i),
            bullets=item.get("bullets", []),
            client_name=item.get("client_name", ""),
            client_location=item.get("client_location", ""),
            min_years=item.get("min_years", 1),
        ))
    neon_db.commit()
    return get_template(role_key, db=neon_db)["clients"]


@app.put("/roles/{role_key}/achievements")
def update_role_achievements(role_key: str, data: list = Body(...),
                             neon_db: Session = Depends(_get_neon_db)):
    role = neon_db.query(Role).filter(Role.key == role_key).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    neon_db.query(RoleAchievement).filter(RoleAchievement.role_id == role.id).delete()
    for i, item in enumerate(data):
        text = item if isinstance(item, str) else item.get("text", "")
        neon_db.add(RoleAchievement(role_id=role.id, text=text, sort_order=i))
    neon_db.commit()
    return get_template(role_key, db=neon_db)["achievements"]


@app.put("/roles/{role_key}/focus")
def update_role_focus(role_key: str, data: list = Body(...),
                      neon_db: Session = Depends(_get_neon_db)):
    role = neon_db.query(Role).filter(Role.key == role_key).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    neon_db.query(RoleFocusArea).filter(RoleFocusArea.role_id == role.id).delete()
    for i, item in enumerate(data):
        area = item if isinstance(item, str) else item.get("area", "")
        neon_db.add(RoleFocusArea(role_id=role.id, area=area, sort_order=i))
    neon_db.commit()
    return get_template(role_key, db=neon_db)["focus"]


@app.post("/validate-email")
def validate_email_endpoint(req: ValidateEmailRequest):
    from_email = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", ""))
    result = validate_email_full(req.email, from_email, skip_smtp=req.skip_smtp)
    return result


@app.post("/generate-jd-resume")
def generate_jd_resume(req: JDResumeRequest,
                       neon_db: Session = Depends(_get_neon_db)):
    """Analyze a job description and generate an ATS-tailored resume."""
    if not get_ai_provider():
        raise HTTPException(
            status_code=500,
            detail="No Groq API key configured. Add GROQ_API_KEY_1 to .env",
        )

    if not req.job_description.strip():
        raise HTTPException(status_code=400, detail="Job description is required")

    profile = _get_profile()

    all_roles = []
    for key in ACTIVE_ROLE_KEYS:
        t = get_template(key, db=neon_db)
        if t:
            all_roles.append(t)

    best_role = all_roles[0] if all_roles else {}
    jd_lower = req.job_description.lower()
    best_score = 0
    for t in all_roles:
        score = 0
        for skill_cat in t.get("skills", {}).values():
            for skill in skill_cat:
                if skill.lower() in jd_lower:
                    score += 1
        if score > best_score:
            best_score = score
            best_role = t

    role_data = {
        "title": best_role.get("title", ""),
        "summary": best_role.get("summary", ""),
        "skills": [
            {"category": cat, "skills": skills}
            for cat, skills in best_role.get("skills", {}).items()
        ],
        "clients": best_role.get("clients", []),
        "achievements": best_role.get("achievements", []),
        "projects": [],
    }

    from resume_templates import ROLE_PROJECTS
    role_key = best_role.get("key", "")
    if role_key in ROLE_PROJECTS:
        role_data["projects"] = ROLE_PROJECTS[role_key]

    result = generate_resume_from_jd(
        jd=req.job_description,
        profile=profile,
        role_data=role_data,
    )

    result["base_role"] = role_key
    result["base_title"] = best_role.get("title", "")
    result["profile"] = {
        "name": profile.get("name", ""),
        "email": profile.get("email", ""),
        "phone": profile.get("phone", ""),
        "location": profile.get("location", ""),
        "linkedin": profile.get("linkedin", ""),
        "github": profile.get("github", ""),
        "education": profile.get("education", ""),
        "graduation_year": profile.get("graduation_year", ""),
    }

    return result


@app.post("/generate-jd-resume/pdf")
def generate_jd_resume_pdf(ai_result: dict):
    """Generate PDF from AI result, adding missing keywords for 100% ATS match."""
    missing = ai_result.get("keywords_missing", [])
    if missing:
        skills = ai_result.get("skills", [])
        existing = set()
        for cat in skills:
            if isinstance(cat, dict):
                for s in cat.get("skills", []):
                    existing.add(s.lower())
            elif isinstance(cat, str):
                existing.add(cat.lower())
        new_skills = [k for k in missing if k.lower() not in existing]
        if new_skills:
            skills.append({"category": "Additional Skills", "skills": new_skills})
            ai_result["skills"] = skills
        ai_result["keywords_missing"] = []
        matched = ai_result.get("keywords_matched", [])
        ai_result["keywords_matched"] = matched + new_skills
        ai_result["match_score"] = 100

    profile = ai_result.get("profile", {}) or _get_profile()

    from resume_templates import generate_pdf_resume_from_data
    pdf_bytes = generate_pdf_resume_from_data(ai_result, profile)

    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=tailored_resume.pdf"},
    )


@app.get("/ai-status")
def ai_status():
    """Check if AI API key is configured."""
    provider = get_ai_provider()
    return {"configured": provider is not None, "provider": provider}


@app.get("/resume/{role_key}/pdf")
def download_resume_pdf(role_key: str, experience_years: int = 4,
                        neon_db: Session = Depends(_get_neon_db)):
    template = get_template(role_key, db=neon_db)
    if not template:
        raise HTTPException(status_code=404, detail="Role not found")
    profile = _get_profile()
    pdf_bytes = generate_pdf_resume(role_key, profile, db=neon_db,
                                    experience_years=experience_years)
    name_slug = (profile.get("name") or "Resume").replace(" ", "_")
    filename = f"{name_slug}_{template['title'].replace(' ', '_')}_Resume.pdf"
    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/resume/{role_key}/latex", response_class=PlainTextResponse)
def download_resume_latex(role_key: str, experience_years: int = 4,
                          neon_db: Session = Depends(_get_neon_db)):
    template = get_template(role_key, db=neon_db)
    if not template:
        raise HTTPException(status_code=404, detail="Role not found")
    profile = _get_profile()
    return make_latex_resume(template, profile, experience_years=experience_years)



_TECTONIC_DIR = Path(__file__).parent / "bin"


def _find_latex_compiler() -> Tuple[str, str]:
    """Find a LaTeX compiler. Auto-downloads tectonic if none found."""
    import shutil as _shutil

    for cmd in ("tectonic", "pdflatex", "xelatex", "lualatex"):
        path = _shutil.which(cmd)
        if path:
            return path, cmd

    local = _TECTONIC_DIR / "tectonic"
    if local.exists() and os.access(str(local), os.X_OK):
        return str(local), "tectonic"

    return _download_tectonic(), "tectonic"


def _download_tectonic() -> str:
    """Download tectonic binary from GitHub releases (no sudo needed)."""
    import platform
    import urllib.request
    import tarfile
    import zipfile
    import json

    _TECTONIC_DIR.mkdir(parents=True, exist_ok=True)
    target = _TECTONIC_DIR / "tectonic"

    machine = platform.machine().lower()
    system = platform.system().lower()

    if machine in ("x86_64", "amd64"):
        arch = "x86_64"
    elif machine in ("aarch64", "arm64"):
        arch = "aarch64"
    else:
        raise RuntimeError(f"Unsupported architecture: {machine}")

    logger.info("Downloading tectonic binary (arch=%s, os=%s)...", arch, system)

    api_url = "https://api.github.com/repos/tectonic-typesetting/tectonic/releases/latest"
    req = urllib.request.Request(api_url, headers={"Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        release = json.loads(resp.read())

    asset_url = None
    for asset in release.get("assets", []):
        name = asset["name"].lower()
        if arch in name and system in name and (name.endswith(".tar.gz") or name.endswith(".zip")):
            asset_url = asset["browser_download_url"]
            break

    if not asset_url:
        names = [a["name"] for a in release.get("assets", [])]
        raise RuntimeError(
            f"Could not find tectonic binary for {system}/{arch}. "
            f"Available: {names}"
        )

    logger.info("Downloading %s", asset_url)
    dl_path = _TECTONIC_DIR / "tectonic_download"
    urllib.request.urlretrieve(asset_url, str(dl_path))

    if asset_url.endswith(".tar.gz"):
        with tarfile.open(str(dl_path), "r:gz") as tf:
            for member in tf.getmembers():
                if member.name.endswith("tectonic") or member.name == "tectonic":
                    member.name = "tectonic"
                    tf.extract(member, path=str(_TECTONIC_DIR))
                    break
    elif asset_url.endswith(".zip"):
        with zipfile.ZipFile(str(dl_path)) as zf:
            for name in zf.namelist():
                if name.endswith("tectonic") or name == "tectonic":
                    data = zf.read(name)
                    target.write_bytes(data)
                    break

    dl_path.unlink(missing_ok=True)

    if not target.exists():
        raise RuntimeError("Failed to extract tectonic binary from download")

    target.chmod(0o755)
    logger.info("Tectonic installed to %s", target)
    return str(target)


@app.post("/resume/compile-latex")
def compile_latex_to_pdf(req: CompileLatexRequest):
    """Compile raw LaTeX source to PDF using tectonic or pdflatex."""
    import subprocess
    import tempfile

    try:
        compiler_path, compiler_name = _find_latex_compiler()
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

    with tempfile.TemporaryDirectory() as tmpdir:
        tex_path = Path(tmpdir) / "resume.tex"
        tex_path.write_text(req.latex, encoding="utf-8")

        if compiler_name == "tectonic":
            cmd = [compiler_path, "--outdir", tmpdir, str(tex_path)]
        else:
            cmd = [compiler_path, "-interaction=nonstopmode", "-halt-on-error",
                   "-output-directory", tmpdir, str(tex_path)]
            # Run twice for cross-references
            subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        pdf_path = Path(tmpdir) / "resume.pdf"
        if not pdf_path.exists():
            log_path = Path(tmpdir) / "resume.log"
            log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
            error_lines = [l for l in log_text.splitlines() if l.startswith("!")]
            stderr = result.stderr or ""
            stdout = result.stdout or ""
            if error_lines:
                detail = "\n".join(error_lines[:10])
            elif stderr:
                detail = stderr[-2000:]
            elif stdout:
                detail = stdout[-2000:]
            else:
                detail = "Compilation failed with no output"
            raise HTTPException(status_code=422, detail=detail)

        pdf_bytes = pdf_path.read_bytes()

    filename = req.filename if req.filename.endswith(".pdf") else req.filename + ".pdf"
    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )



@app.patch("/records/{record_id}/cc")
def update_record_cc(record_id: int, data: UpdateCCRequest, db: Session = Depends(_get_db)):
    """Update just the CC emails on a record."""
    record = db.query(Record).filter(Record.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    record.cc_emails = data.cc_emails
    db.commit()
    db.refresh(record)
    return {"id": record.id, "cc_emails": record.cc_emails}


@app.get("/resumes/download-all")
def download_all_resumes(neon_db: Session = Depends(_get_neon_db)):
    """Download all generated resumes as a single ZIP file."""
    import zipfile

    profile = _get_profile()
    name_slug = (profile.get("name") or "Resume").replace(" ", "_")
    roles = list_templates(db=neon_db)

    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for t in roles:
            key = t["key"]
            try:
                pdf_bytes = generate_pdf_resume(key, profile, db=neon_db)
                role_slug = t["title"].replace(" ", "_")
                filename = f"{name_slug}_{role_slug}_Resume.pdf"
                zf.writestr(filename, pdf_bytes)
            except Exception:
                pass
    buf.seek(0)

    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{name_slug}_All_Resumes.zip"'},
    )


@app.post("/resumes/generate")
def regenerate_resumes():
    load_dotenv(override=True)
    count = _generate_all_resumes()
    return {"detail": f"Regenerated {count} resume PDFs."}


@app.get("/resumes/status")
def resume_cache_status(neon_db: Session = Depends(_get_neon_db)):
    roles = list_templates(db=neon_db)
    total = len(roles)
    cached = sum(1 for t in roles if (RESUME_DIR / f"{t['key']}.pdf").exists())
    return {"total": total, "cached": cached, "ready": cached == total}


@app.get("/records", response_model=list[RecordOut])
def list_records(db: Session = Depends(_get_db)):
    return db.query(Record).order_by(Record.created_at.desc()).all()


@app.post("/records", response_model=RecordOut)
def create_record(data: RecordCreate, db: Session = Depends(_get_db)):
    from email_checker import validate_syntax, check_typo, check_mx, check_disposable
    to = data.to_email.strip().lower()

    ok, reason = validate_syntax(to)
    if not ok:
        raise HTTPException(status_code=422, detail=f"Invalid email: {reason}")

    has_typo, suggestion, typo_detail = check_typo(to)
    if has_typo:
        raise HTTPException(
            status_code=422,
            detail=f"Possible typo in email domain: {typo_detail}. Did you mean {suggestion}?"
        )

    ok, reason = check_disposable(to)
    if not ok:
        raise HTTPException(status_code=422, detail=f"Blocked: {reason}")

    domain = to.rsplit("@", 1)[-1]
    mx_ok, mx_reason, _ = check_mx(domain)
    if not mx_ok:
        raise HTTPException(status_code=422, detail=f"Email domain invalid: {mx_reason}")

    record = Record(
        to_email=to,
        cc_emails=data.cc_emails,
        hr_name=data.hr_name,
        company_name=data.company_name,
        role_key=data.role_key,
        experience_years=data.experience_years,
        custom_subject=data.custom_subject,
        custom_body=data.custom_body,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@app.put("/records/{record_id}", response_model=RecordOut)
def update_record(record_id: int, data: RecordCreate, db: Session = Depends(_get_db)):
    record = db.query(Record).filter(Record.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    record.to_email = data.to_email
    record.cc_emails = data.cc_emails
    record.hr_name = data.hr_name
    record.company_name = data.company_name
    record.role_key = data.role_key
    record.experience_years = data.experience_years
    record.custom_subject = data.custom_subject
    record.custom_body = data.custom_body
    db.commit()
    db.refresh(record)
    return record


@app.delete("/records/{record_id}")
def delete_record(record_id: int, db: Session = Depends(_get_db)):
    record = db.query(Record).filter(Record.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    db.delete(record)
    db.commit()
    return {"detail": "Record removed"}


@app.delete("/records")
def clear_all_records(db: Session = Depends(_get_db)):
    count = db.query(Record).delete()
    db.commit()
    return {"detail": f"Cleared {count} record(s)"}


@app.post("/records/{record_id}/send", response_model=SendResult)
def send_one(record_id: int, db: Session = Depends(_get_db)):
    record = db.query(Record).filter(Record.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    result = _send_single_record(record, db)
    db.commit()

    sent = 1 if result["status"] == "sent" else 0
    failed = 1 - sent
    errors = [result] if result["status"] == "failed" else []
    return SendResult(sent=sent, failed=failed, errors=errors)


@app.post("/send-all", response_model=SendResult)
def send_all(db: Session = Depends(_get_db)):
    records = db.query(Record).all()
    if not records:
        raise HTTPException(
            status_code=400,
            detail="No records in the queue to send.",
        )

    from_email = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", ""))
    profile = _get_profile()
    host, port, user, password, sender = _get_smtp_settings()

    sent = 0
    failed = 0
    errors = []

    ctx = ssl.create_default_context()
    try:
        smtp_server = smtplib.SMTP_SSL(host, port, context=ctx, timeout=30)
        smtp_server.login(user, password)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Cannot connect to mail server: {exc}",
        )

    try:
        for record in records:
            to_result = validate_email_full(record.to_email, from_email,
                                            skip_smtp=True)
            if not to_result["valid"]:
                failed += 1
                errors.append({
                    "id": record.id, "status": "failed",
                    "error": f"TO validation failed: {to_result['reason']}",
                })
                continue

            cc_list = _parse_cc_emails(record.cc_emails)
            valid_cc, skipped_cc = _validate_and_filter_cc(cc_list, from_email)

            exp_years = getattr(record, "experience_years", 4) or 4

            subject, body = _compose_message(
                record.hr_name, record.company_name,
                record.role_key, record.custom_subject, record.custom_body,
                experience_years=exp_years,
            )

            try:
                pdf_bytes = _get_resume_for_send(record.role_key, exp_years)
            except Exception as exc:
                failed += 1
                errors.append({
                    "id": record.id, "status": "failed",
                    "error": f"Resume generation failed for '{record.role_key}': {exc}",
                })
                continue

            name_slug = (profile.get("name") or "Resume").replace(" ", "_")
            custom_resume_path = os.getenv("CUSTOM_RESUME_PATH", "").strip()
            if custom_resume_path and Path(custom_resume_path).exists():
                pdf_filename = f"{name_slug}_Resume.pdf"
            else:
                role_slug = _get_role_title(record.role_key).replace(" ", "_")
                pdf_filename = f"{name_slug}_{role_slug}_Resume.pdf"

            from email.mime.multipart import MIMEMultipart
            from email.mime.text import MIMEText
            from email.mime.base import MIMEBase
            from email import encoders as _encoders

            msg = MIMEMultipart("mixed")
            msg["Subject"] = subject
            msg["From"] = sender
            msg["To"] = record.to_email
            if valid_cc:
                msg["Cc"] = ", ".join(valid_cc)

            alt = MIMEMultipart("alternative")
            alt.attach(MIMEText(body, "plain", "utf-8"))
            alt.attach(MIMEText(_plain_to_html(body), "html", "utf-8"))
            msg.attach(alt)

            mime_t, _ = mimetypes.guess_type(pdf_filename)
            if mime_t:
                mt, st = mime_t.split("/", 1)
            else:
                mt, st = "application", "octet-stream"
            attachment = MIMEBase(mt, st)
            attachment.set_payload(pdf_bytes)
            _encoders.encode_base64(attachment)
            attachment.add_header("Content-Disposition", "attachment",
                                  filename=pdf_filename)
            msg.attach(attachment)

            all_recipients = [record.to_email] + valid_cc

            try:
                try:
                    smtp_server.sendmail(sender, all_recipients,
                                         msg.as_string())
                except (smtplib.SMTPServerDisconnected, OSError):
                    smtp_server = smtplib.SMTP_SSL(
                        host, port, context=ctx, timeout=30)
                    smtp_server.login(user, password)
                    smtp_server.sendmail(sender, all_recipients,
                                         msg.as_string())
            except Exception as exc:
                failed += 1
                errors.append({
                    "id": record.id, "status": "failed",
                    "error": str(exc), "skipped_cc": skipped_cc,
                })
                continue

            db.delete(record)
            sent += 1
    finally:
        try:
            smtp_server.quit()
        except Exception:
            pass

    db.commit()
    return SendResult(sent=sent, failed=failed, errors=errors)


@app.post("/send-direct")
async def send_direct(
    to_email: str = Form(...),
    cc_emails: str = Form(""),
    hr_name: str = Form(""),
    company_name: str = Form(""),
    role_key: str = Form("python_developer"),
    experience_years: int = Form(4),
    custom_subject: str = Form(""),
    custom_body: str = Form(""),
    template_style: str = Form(""),
    resume_file: Optional[UploadFile] = File(None),
    skip_validation: str = Form("false"),
):
    to_email = to_email.strip()
    if not to_email:
        raise HTTPException(status_code=400, detail="to_email is required")

    from_email = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", ""))

    if skip_validation.lower() not in ("true", "1", "yes"):
        to_result = validate_email_full(to_email, from_email, skip_smtp=True)
        if not to_result["valid"]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid email: {to_result['reason']}",
            )

    cc_list = _parse_cc_emails(cc_emails)
    valid_cc, skipped_cc = _validate_and_filter_cc(cc_list, from_email)

    subject, body = _compose_message(
        hr_name, company_name, role_key,
        custom_subject, custom_body,
        experience_years=experience_years,
        template_style=template_style,
    )

    profile = _get_profile()
    name_slug = (profile.get("name") or "Resume").replace(" ", "_")
    used_uploaded = False

    if resume_file and resume_file.filename:
        pdf_bytes = await resume_file.read()
        if not pdf_bytes:
            raise HTTPException(status_code=400, detail="Uploaded resume file is empty")
        ext = Path(resume_file.filename).suffix or ".pdf"
        pdf_filename = f"{name_slug}_Resume{ext}"
        used_uploaded = True
    else:
        try:
            pdf_bytes = _get_resume_for_send(role_key, experience_years)
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"Could not generate resume for role '{role_key}': {exc}",
            )
        role_slug = _get_role_title(role_key).replace(" ", "_")
        pdf_filename = f"{name_slug}_{role_slug}_Resume.pdf"

    try:
        _send_email(to_email, subject, body, pdf_bytes, pdf_filename,
                     cc_emails=valid_cc)
        return {
            "status": "sent",
            "to": to_email,
            "cc_sent": valid_cc,
            "skipped_cc": skipped_cc,
            "resume": "uploaded" if used_uploaded else "generated",
        }
    except Exception as exc:
        logger.error("SMTP send failed for %s: %s", to_email, exc)
        raise HTTPException(
            status_code=502,
            detail=f"Email send failed: {exc}",
        )


