# Email Resume - Complete API Documentation

**Base URL:** `http://localhost:8001` (local) or your deployed backend URL

All endpoints (except `/auth/*`) require a valid JWT token when `APP_PASSWORD` is set. Include the token as: `Authorization: Bearer <access_token>`

---

## Quick Start

### 1. Login (if auth enabled)
```bash
curl -X POST http://localhost:8001/auth/login \
  -H "Content-Type: application/json" \
  -d '{"password": "your-password"}'
```
Save the `access_token` from the response and pass it in all subsequent requests:
```bash
-H "Authorization: Bearer <access_token>"
```

### 2. Send with Auto-Generated Resume
```bash
curl -X POST http://localhost:8001/send-direct \
  -H "Authorization: Bearer <token>" \
  -F "to_email=hr@company.com" \
  -F "hr_name=John" \
  -F "company_name=Google" \
  -F "role_key=ai_ml_data_science" \
  -F "experience_years=4" \
  -F "template_style=highlights"
```

### 3. Send with Your Own Resume (Dynamic Upload)
```bash
curl -X POST http://localhost:8001/send-direct \
  -H "Authorization: Bearer <token>" \
  -F "to_email=hr@company.com" \
  -F "hr_name=John" \
  -F "company_name=Google" \
  -F "role_key=python_developer" \
  -F "experience_years=4" \
  -F "template_style=simple" \
  -F "resume_file=@/path/to/your/resume.pdf"
```

### 4. Send with Custom Subject and Body
```bash
curl -X POST http://localhost:8001/send-direct \
  -H "Authorization: Bearer <token>" \
  -F "to_email=hr@company.com" \
  -F "role_key=python_developer" \
  -F "custom_subject=Application for Python Developer" \
  -F "custom_body=Hi, please find my resume attached." \
  -F "resume_file=@/path/to/resume.pdf"
```

---

## Available Roles

| Role Key | Friendly Title | Skill Categories | ATS Keywords |
|---|---|---|---|
| `python_developer` | Python Developer | 11 | 99 |
| `ai_ml_data_science` | AI/ML & Data Science Engineer | 16 | 153 |
| `data_engineer` | Data Engineer | 11 | ~95 |
| `cloud_devops_engineer` | DevOps Engineer | 11 | ~90 |
| `software_engineer` | Software Engineer | 11 | ~90 |
| `software_tester_qa` | QA Engineer | 12 | ~85 |
| `frontend_developer` | Frontend Developer | 12 | ~85 |
| `backend_engineer` | Backend Developer | 13 | 102 |
| `full_stack_developer` | Full-Stack Python Developer | 12 | ~90 |
| `react_native_developer` | React Native Developer | 12 | ~85 |
| `seo_digital_marketing` | Digital Marketing Specialist | 6 | ~55 |
| `data_analytics` | Data Analyst / Business Intelligence | 11 | ~90 |

## Email Template Styles

| Style Key | Label | Description |
|---|---|---|
| `simple` | Simple | Short, direct application email |
| `highlights` | With Highlights | Includes skill highlights with years |
| `professional` | Professional | Professional format with phone |
| `key_highlights` | Key Highlights | Category-based skill highlights |
| `formal` | Formal | Formal application letter |
| `direct` | Direct | Direct, confident tone |
| `linkedin_inquiry` | LinkedIn Inquiry | Ask for JD details from LinkedIn post |
| `profile_inquiry` | Profile Inquiry | Privacy-conscious inquiry |
| `role_fit` | Role Fit Check | Quick role-fit check |

---

## API Endpoints

### 0. Authentication

#### Check Auth Status (public)
**`GET /auth/status`**
```bash
curl http://localhost:8001/auth/status
```
**Response:**
```json
{"auth_required": true}
```

#### Login (public)
**`POST /auth/login`**
```bash
curl -X POST http://localhost:8001/auth/login \
  -H "Content-Type: application/json" \
  -d '{"password": "your-password"}'
```
**Response:**
```json
{
  "access_token": "eyJhbG...",
  "refresh_token": "eyJhbG...",
  "expires_in": 1800
}
```
| Field | Description |
|-------|-------------|
| `access_token` | JWT token for API requests (30 min TTL) |
| `refresh_token` | Token to get new access tokens (7 day TTL) |
| `expires_in` | Access token lifetime in seconds (1800 = 30 min) |

#### Refresh Access Token (public)
**`POST /auth/refresh`**
```bash
curl -X POST http://localhost:8001/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "eyJhbG..."}'
```
**Response:**
```json
{
  "access_token": "eyJhbG...",
  "expires_in": 1800
}
```

---

### 1. Send Email (Direct)

**`POST /send-direct`** - Send email immediately with optional resume upload

**Content-Type:** `multipart/form-data`

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `to_email` | string | Yes | - | Recipient email |
| `cc_emails` | string | No | `""` | Comma-separated CC emails |
| `hr_name` | string | No | `""` | HR person's name (used in greeting) |
| `company_name` | string | No | `""` | Company name (used in "at Company") |
| `role_key` | string | No | `python_developer` | Role key from Available Roles table |
| `experience_years` | int | No | `4` | Years of experience (1-10) |
| `custom_subject` | string | No | `""` | Override auto-generated subject |
| `custom_body` | string | No | `""` | Override auto-generated body |
| `template_style` | string | No | `""` | Email style key |
| `resume_file` | file | No | - | Upload your own PDF/DOC resume |

**Response:**
```json
{
  "status": "queued",
  "to": "hr@company.com",
  "cc_sent": ["cc1@company.com"],
  "skipped_cc": [],
  "resume": "uploaded"
}
```

**How resume attachment works:**
- If `resume_file` is provided: your uploaded file is attached
- If not provided: a LaTeX-generated PDF resume is auto-created using the role's skills and experience from the database

---

### 2. Message Preview

**`POST /message-preview`** - Preview the email subject and body without sending

```bash
curl -X POST http://localhost:8001/message-preview \
  -H "Content-Type: application/json" \
  -d '{
    "role_key": "ai_ml_data_science",
    "hr_name": "John",
    "company_name": "Google",
    "experience_years": 4,
    "template_style": "highlights"
  }'
```

**Response:**
```json
{
  "subject": "Application for AI/ML & Data Science Engineer Position",
  "body": "Hello Team,\n\nI came across your AI/ML & Data Science Engineer opening..."
}
```

---

### 3. Email Validation (Enhanced)

**`POST /validate-email`** - Full email verification with 14 checks and confidence score

```bash
curl -X POST http://localhost:8001/validate-email \
  -H "Content-Type: application/json" \
  -d '{"email": "hr@google.com", "skip_smtp": false}'
```

**Parameters:**
| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `email` | string | required | Email address to validate |
| `skip_smtp` | bool | `false` | Skip SMTP mailbox verification (faster but less accurate) |

**Response:**
```json
{
  "valid": true,
  "email": "hr@google.com",
  "reason": "all checks passed",
  "suggestion": null,
  "score": 95,
  "score_label": "excellent",
  "domain_info": {
    "is_free_provider": false,
    "domain": "google.com",
    "has_spf": true,
    "has_dmarc": true,
    "is_catchall": false,
    "domain_age_days": 1200
  },
  "checks": [
    {"name": "syntax", "ok": true, "detail": "ok"},
    {"name": "typo_check", "ok": true, "detail": "ok"},
    {"name": "disposable", "ok": true, "detail": "ok"},
    {"name": "reserved_domain", "ok": true, "detail": "ok"},
    {"name": "role_address", "ok": true, "detail": "ok"},
    {"name": "mx_records", "ok": true, "detail": "ok"},
    {"name": "dns_health", "ok": true, "detail": "ok"},
    {"name": "private_ip", "ok": true, "detail": "ok"},
    {"name": "spf", "ok": true, "detail": "SPF record found (strict policy)"},
    {"name": "dmarc", "ok": true, "detail": "DMARC policy: reject (strong protection)"},
    {"name": "dnsbl", "ok": true, "detail": "not on any DNS blacklist"},
    {"name": "domain_age", "ok": true, "detail": "domain SOA serial indicates established domain"},
    {"name": "catchall", "ok": true, "detail": "not catch-all"},
    {"name": "smtp_verify", "ok": true, "detail": "ok"}
  ]
}
```

**Checks performed (in order):**
1. **syntax** — RFC-compliant email format validation
2. **typo_check** — Detects 50+ common domain typos (gmial→gmail, etc.) with auto-suggestion
3. **disposable** — Blocks 65+ known disposable/temporary email providers
4. **reserved_domain** — Blocks RFC 2606 reserved domains (example.com, test.com, localhost) and reserved TLDs (.local, .invalid, .test)
5. **role_address** — Flags system addresses (noreply, postmaster, bounce, etc.)
6. **mx_records** — DNS MX record lookup with RFC 7505 null MX detection
7. **dns_health** — A/AAAA record verification
8. **private_ip** — Blocks loopback, private, and reserved IP addresses (127.x, 10.x, 192.168.x)
9. **spf** — SPF record check with multi-string TXT record parsing
10. **dmarc** — DMARC policy check (none/quarantine/reject)
11. **dnsbl** — DNS Blacklist check on MX host IPs (Spamhaus, SpamCop, Barracuda) — warning only
12. **domain_age** — SOA-based domain age estimation — informational only, never blocks
13. **catchall** — Detects catch-all domains that accept any address
14. **smtp_verify** — RCPT TO mailbox verification with smart MAIL FROM (uses recipient domain, not gmail.com)

**Score weights:** syntax (15), typo_check (10), disposable (10), reserved_domain (10), role_address (5), mx_records (15), dns_health (5), private_ip (5), spf (5), dmarc (5), dnsbl (5), domain_age (5), catchall (0), smtp_verify (5)

**Score ranges:** 90-100 = excellent, 75-89 = good, 50-74 = fair, 30-49 = poor, 0-29 = very poor

---

### 4. Mail Queue (Bulk Send)

#### Add to Queue
**`POST /records`**
```bash
curl -X POST http://localhost:8001/records \
  -H "Content-Type: application/json" \
  -d '{
    "to_email": "hr@company.com",
    "cc_emails": "cc1@company.com",
    "hr_name": "John",
    "company_name": "Google",
    "role_key": "ai_ml_data_science",
    "experience_years": 4
  }'
```

#### List Queue
**`GET /records`**
```bash
curl http://localhost:8001/records
```

#### Update Record
**`PUT /records/{id}`**
```bash
curl -X PUT http://localhost:8001/records/1 \
  -H "Content-Type: application/json" \
  -d '{
    "to_email": "new@company.com",
    "role_key": "python_developer",
    "experience_years": 5
  }'
```

#### Delete Record
**`DELETE /records/{id}`**
```bash
curl -X DELETE http://localhost:8001/records/1
```

#### Clear All Records
**`DELETE /records`**
```bash
curl -X DELETE http://localhost:8001/records
```

#### Update CC Only
**`PATCH /records/{id}/cc`**
```bash
curl -X PATCH http://localhost:8001/records/1 \
  -H "Content-Type: application/json" \
  -d '{"cc_emails": "cc1@co.com, cc2@co.com"}'
```

#### Send One Record
**`POST /records/{id}/send`**
```bash
curl -X POST http://localhost:8001/records/1/send
```

#### Send All Records
**`POST /send-all`**
```bash
curl -X POST http://localhost:8001/send-all
```

**Response:**
```json
{
  "sent": 5,
  "failed": 1,
  "errors": [{"id": 3, "status": "failed", "error": "reason"}]
}
```

---

### 5. Profile

#### Get Profile
**`GET /profile`**
```bash
curl http://localhost:8001/profile
```

#### Update Profile
**`PUT /profile`**
```bash
curl -X PUT http://localhost:8001/profile \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Your Name",
    "email": "you@email.com",
    "phone": "+91-9999999999",
    "location": "City, Country",
    "linkedin": "https://linkedin.com/in/you",
    "github": "https://github.com/you",
    "education": "B.Tech, XYZ College",
    "graduation_year": "2020 -- 2024",
    "experience_years": "4+",
    "company_1_name": "Company A",
    "company_1_role": "Software Engineer",
    "company_1_location": "Remote",
    "company_1_duration": "Oct 2022 -- Present",
    "company_2_name": "Company B",
    "company_2_role": "Junior Developer",
    "company_2_location": "City",
    "company_2_duration": "Jun 2020 -- Sep 2022"
  }'
```

---

### 6. Roles (Resume Templates)

#### List Active Roles
**`GET /roles`**
```bash
curl http://localhost:8001/roles
```

#### List All Roles (including inactive)
**`GET /roles?all=true`**
```bash
curl "http://localhost:8001/roles?all=true"
```

#### Get Role Detail
**`GET /roles/{key}`**
```bash
curl http://localhost:8001/roles/ai_ml_data_science
```

**Response includes:** title, summary, skills (categorized), clients (project experience), achievements, focus areas

#### Create Role
**`POST /roles`**
```bash
curl -X POST http://localhost:8001/roles \
  -H "Content-Type: application/json" \
  -d '{"key": "flutter_developer", "title": "Flutter Developer"}'
```

#### Update Role
**`PUT /roles/{key}`**
```bash
curl -X PUT http://localhost:8001/roles/flutter_developer \
  -H "Content-Type: application/json" \
  -d '{"title": "Flutter/Dart Developer", "summary": "Cross-platform mobile apps"}'
```

#### Delete Role
**`DELETE /roles/{key}`**
```bash
curl -X DELETE http://localhost:8001/roles/flutter_developer
```

#### Get Skills
**`GET /roles/{key}/skills`**
```bash
curl http://localhost:8001/roles/ai_ml_data_science/skills
```

#### Update Skills (Replace All)
**`PUT /roles/{key}/skills`**
```bash
curl -X PUT http://localhost:8001/roles/ai_ml_data_science/skills \
  -H "Content-Type: application/json" \
  -d '[
    {"category": "Languages", "skills": ["Python", "SQL", "JavaScript"]},
    {"category": "Frameworks", "skills": ["FastAPI", "Django", "Flask"]},
    {"category": "Databases", "skills": ["PostgreSQL", "MongoDB", "Redis"]}
  ]'
```

#### Update Experience (Replace All)
**`PUT /roles/{key}/experience`**
```bash
curl -X PUT http://localhost:8001/roles/ai_ml_data_science/experience \
  -H "Content-Type: application/json" \
  -d '[
    {
      "position_index": 0,
      "client_name": "Client A",
      "client_location": "Remote",
      "min_years": 2,
      "bullets": [
        "Built REST APIs serving 10K+ requests/day",
        "Implemented ML pipeline for real-time predictions"
      ]
    }
  ]'
```

#### Update Achievements
**`PUT /roles/{key}/achievements`**
```bash
curl -X PUT http://localhost:8001/roles/ai_ml_data_science/achievements \
  -H "Content-Type: application/json" \
  -d '["Reduced API latency by 40%", "Built CI/CD pipeline"]'
```

#### Update Focus Areas
**`PUT /roles/{key}/focus`**
```bash
curl -X PUT http://localhost:8001/roles/ai_ml_data_science/focus \
  -H "Content-Type: application/json" \
  -d '["Machine Learning", "REST API Development", "Cloud Architecture"]'
```

---

### 7. Resume Download

#### Download PDF
**`GET /resume/{key}/pdf?experience_years=4`**
```bash
curl -o resume.pdf "http://localhost:8001/resume/ai_ml_data_science/pdf?experience_years=4"
```

#### Download LaTeX Source
**`GET /resume/{key}/latex?experience_years=4`**
```bash
curl -o resume.tex "http://localhost:8001/resume/ai_ml_data_science/latex?experience_years=4"
```

#### Compile Custom LaTeX to PDF
**`POST /resume/compile-latex`**
```bash
curl -X POST http://localhost:8001/resume/compile-latex \
  -H "Content-Type: application/json" \
  -d '{"latex": "\\documentclass{article}...", "filename": "my_resume.pdf"}'
```

#### Download All Resumes as ZIP
**`GET /resumes/download-all`**
```bash
curl -o all_resumes.zip http://localhost:8001/resumes/download-all
```

#### Regenerate All Cached PDFs
**`POST /resumes/generate`**
```bash
curl -X POST http://localhost:8001/resumes/generate
```

#### Check Resume Cache Status
**`GET /resumes/status`**
```bash
curl http://localhost:8001/resumes/status
```

---

### 8. Template Styles

**`GET /template-styles`** - List all available email template styles
```bash
curl http://localhost:8001/template-styles
```

---

### 9. AI Resume from Job Description

#### Generate Resume from JD
**`POST /generate-jd-resume`** - Groq AI analyzes a job description and generates an ATS-matched resume
```bash
curl -X POST http://localhost:8001/generate-jd-resume \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "job_description": "We are looking for a Python Developer with 4+ years...",
    "experience_years": 4
  }'
```
**Response:**
```json
{
  "matched_role": "python_developer",
  "matched_title": "Python Developer",
  "match_score": 85,
  "keywords_matched": ["Python", "Django", "REST API"],
  "keywords_missing": ["GraphQL"],
  "summary": "Experienced Python developer...",
  "skills": [{"category": "Languages", "skills": ["Python", "SQL"]}],
  "experience": [...],
  "projects": [...],
  "achievements": [...]
}
```

#### Download PDF with 100% ATS Match
**`POST /generate-jd-resume/pdf`** - Takes the AI result and generates a PDF with missing keywords added
```bash
curl -X POST http://localhost:8001/generate-jd-resume/pdf \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '<full AI result JSON from above>' \
  -o resume_tailored.pdf
```

#### Check AI Status
**`GET /ai-status`** - Check if Groq API key is configured
```bash
curl http://localhost:8001/ai-status \
  -H "Authorization: Bearer <token>"
```
**Response:**
```json
{"configured": true, "provider": "groq"}
```

---

## Template Placeholders

These placeholders are auto-filled in email templates:

| Placeholder | Source | Example |
|---|---|---|
| `{greeting}` | HR name | "Hi John," or "Hey there," |
| `{at_company}` | Company name | " at Google" or "" |
| `{role_title}` | Role friendly title | "AI/ML Engineer" |
| `{role_domain}` | Role domain text | "AI/ML engineering, Python backend..." |
| `{role_summary}` | Role summary text | "building AI/ML solutions..." |
| `{your_role_title}` | "Senior" + role title | "Senior AI/ML Engineer" |
| `{top_skills}` | Top 5 skills from DB | "Python, TensorFlow, PyTorch, AWS, Docker" |
| `{top_skills_short}` | Top 3 skills | "Python, TensorFlow, PyTorch" |
| `{skill_highlights}` | Skill: X+ years format | "Python: 4+ years\nTensorFlow: 4+ years" |
| `{category_highlights}` | Category: skills format | "Languages: Python, SQL, JavaScript" |
| `{your_name}` | From profile | "Your Name" |
| `{your_email}` | From profile | "you@email.com" |
| `{your_phone}` | From profile | "+91-9999999999" |
| `{experience_years}` | From form input | "4" |

---

## Testing Checklist

### 1. Test Send with Uploaded Resume
```bash
curl -X POST http://localhost:8001/send-direct \
  -F "to_email=your-test@gmail.com" \
  -F "role_key=python_developer" \
  -F "experience_years=4" \
  -F "template_style=simple" \
  -F "resume_file=@./test_resume.pdf"
```
Verify: Email received with your uploaded PDF attached.

### 2. Test Send with Auto-Generated Resume
```bash
curl -X POST http://localhost:8001/send-direct \
  -F "to_email=your-test@gmail.com" \
  -F "hr_name=Test" \
  -F "company_name=TestCo" \
  -F "role_key=ai_ml_data_science" \
  -F "experience_years=5" \
  -F "template_style=key_highlights"
```
Verify: Email received with auto-generated AI/ML resume attached.

### 3. Test All Roles Have Skills
```bash
for role in python_developer ai_ml_data_science data_engineer \
  cloud_devops_engineer software_engineer software_tester_qa \
  frontend_developer backend_engineer full_stack_developer \
  react_native_developer seo_digital_marketing data_analytics; do
  count=$(curl -s "http://localhost:8001/roles/$role/skills" | python3 -c \
    "import json,sys; print(len(json.load(sys.stdin)))")
  echo "$role: $count categories"
done
```

### 4. Test All Template Styles
```bash
for style in simple highlights professional key_highlights formal \
  direct linkedin_inquiry profile_inquiry role_fit; do
  echo "=== $style ==="
  curl -s http://localhost:8001/message-preview \
    -H "Content-Type: application/json" \
    -d "{\"role_key\":\"python_developer\",\"template_style\":\"$style\",\"hr_name\":\"John\",\"company_name\":\"Google\"}" \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['subject'][:80])"
done
```

### 5. Test Email Validation
```bash
curl -s http://localhost:8001/validate-email \
  -H "Content-Type: application/json" \
  -d '{"email": "test@gmail.com"}' | python3 -m json.tool
```

### 6. Test Resume PDF Download
```bash
curl -o test.pdf "http://localhost:8001/resume/python_developer/pdf?experience_years=4"
```

---

## Environment Variables (.env)

| Variable | Required | Description |
|---|---|---|
| `SMTP_HOST` | Yes | SMTP server (e.g. smtp.gmail.com) |
| `SMTP_PORT` | No | SMTP port (default: 465) |
| `SMTP_USER` | Yes | SMTP login email |
| `SMTP_PASSWORD` | Yes | SMTP app password |
| `SMTP_FROM` | No | Sender email (defaults to SMTP_USER) |
| `NEON_DATABASE_URL` | Yes | Neon PostgreSQL connection string |
| `YOUR_NAME` | No | Fallback name if DB profile empty |
| `YOUR_EMAIL` | No | Fallback email |
| `YOUR_PHONE` | No | Fallback phone |
| `APP_PASSWORD` | No | Login password (enables JWT auth when set) |
| `JWT_SECRET` | No | JWT signing key (auto-derived from APP_PASSWORD if not set) |
| `GROQ_API_KEY_1` | No | Primary Groq API key for AI resume generation |
| `GROQ_API_KEY_2` | No | Fallback Groq API key |
| `CUSTOM_RESUME_PATH` | No | Path to a fixed resume file to use always |
| `FRONTEND_URL` | No | Comma-separated frontend URLs for CORS |

---

## Running

```bash
# Backend
cd backend
source .venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8001 --reload

# Frontend
cd frontend
npm run dev
```

Frontend runs on `http://localhost:3000`. Set `NEXT_PUBLIC_API_URL=http://localhost:8001` in `frontend/.env.local`.
