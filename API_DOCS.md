# Email Resume API Documentation

**Base URL:** `http://localhost:8000`  
**Backend:** FastAPI (Python)  
**Source:** `backend/main.py`

---

## Quick Start

```bash
# Start backend
cd backend && uvicorn main:app --reload --port 8000

# Start frontend
cd frontend && npm run dev
```

**Required `.env` file in `backend/`:**
```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_google_app_password
NEON_DATABASE_URL=postgresql://user:pass@host/db
CUSTOM_RESUME_PATH=/path/to/default_resume.pdf   # optional
FRONTEND_URL=http://localhost:3000                # optional
```

---

## Profile

### GET /profile
Get user profile (name, email, phone, links, company info).

```bash
curl http://localhost:8000/profile
```

**Response:**
```json
{
  "name": "Mohit Sengar",
  "email": "mohitsengar154@gmail.com",
  "phone": "+91 9109126086",
  "location": "India",
  "linkedin": "https://linkedin.com/in/mohit",
  "github": "https://github.com/mohit",
  "portfolio": "",
  "education": "B.Tech, XYZ College",
  "graduation_year": "2018",
  "experience_years": "6+",
  "company_1_name": "TCS",
  "company_1_role": "Senior Software Engineer",
  "company_1_location": "Pune",
  "company_1_duration": "Oct 2020 -- Present",
  "company_2_name": "Infosys",
  "company_2_role": "Software Engineer",
  "company_2_location": "Bangalore",
  "company_2_duration": "Jun 2018 -- Sep 2020"
}
```

### PUT /profile
Update user profile. All fields optional.

```bash
curl -X PUT http://localhost:8000/profile \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Mohit Sengar",
    "email": "mohitsengar154@gmail.com",
    "phone": "+91 9109126086",
    "location": "India"
  }'
```

**Fields:** `name`, `email`, `phone`, `location`, `linkedin`, `github`, `portfolio`, `education`, `graduation_year`, `experience_years`, `company_1_name`, `company_1_role`, `company_1_location`, `company_1_duration`, `company_2_name`, `company_2_role`, `company_2_location`, `company_2_duration`

---

## Roles

### GET /roles
List active roles used in email sending.

```bash
curl http://localhost:8000/roles          # active roles only
curl http://localhost:8000/roles?all=true  # all roles
```

**Response:**
```json
[
  { "key": "ai_ml_engineer", "title": "AI/ML Engineer -- Python Backend" },
  { "key": "data_engineer", "title": "Data Engineer -- ETL Pipeline" },
  { "key": "python_developer", "title": "Python Developer -- Backend" }
]
```

**Active role keys:** `python_developer`, `ai_ml_engineer`, `data_engineer`, `cloud_devops_engineer`, `seo_digital_marketing`, `software_engineer`

### GET /roles/{key}
Get full role detail including skills, experience, achievements.

```bash
curl http://localhost:8000/roles/ai_ml_engineer
```

**Response:**
```json
{
  "key": "ai_ml_engineer",
  "title": "AI/ML Engineer -- Python Backend",
  "previous_title": "Software Developer",
  "summary": "Senior Software Engineer with 6+ years...",
  "coursework": "Machine Learning, Deep Learning...",
  "skills": {
    "Programming": ["Python", "SQL", "JavaScript"],
    "Backend": ["FastAPI", "Django", "Flask"],
    "AI & ML": ["TensorFlow", "PyTorch", "LangChain"]
  },
  "clients": [
    {
      "position_index": 0,
      "client_name": "Project Alpha",
      "client_location": "Remote",
      "min_years": 2,
      "bullets": ["Built REST API serving 10K req/day"]
    }
  ],
  "achievements": ["Reduced API latency by 40%"],
  "focus": ["GenAI Integration", "Backend Architecture"]
}
```

### POST /roles
Create a new role.

```bash
curl -X POST http://localhost:8000/roles \
  -H "Content-Type: application/json" \
  -d '{
    "key": "frontend_developer",
    "title": "Frontend Developer -- React"
  }'
```

| Field | Required | Type | Example |
|-------|----------|------|---------|
| `key` | YES | string | `"frontend_developer"` (lowercase, underscores only) |
| `title` | YES | string | `"Frontend Developer -- React"` |
| `summary` | no | string | `""` |
| `previous_title` | no | string | `""` |
| `coursework` | no | string | `""` |

### PUT /roles/{key}
Update role fields.

```bash
curl -X PUT http://localhost:8000/roles/ai_ml_engineer \
  -H "Content-Type: application/json" \
  -d '{
    "title": "AI/ML Engineer -- GenAI",
    "summary": "Updated summary...",
    "previous_title": "Software Developer",
    "coursework": "ML, DL, NLP"
  }'
```

### DELETE /roles/{key}
Delete a role.

```bash
curl -X DELETE http://localhost:8000/roles/frontend_developer
# Response: { "detail": "Role 'frontend_developer' deleted" }
```

### GET /roles/{key}/skills
Get categorized skills for a role.

```bash
curl http://localhost:8000/roles/ai_ml_engineer/skills
```

**Response:**
```json
[
  { "category": "Programming", "skills": ["Python", "SQL", "JavaScript"] },
  { "category": "Backend", "skills": ["FastAPI", "Django", "Flask"] }
]
```

### PUT /roles/{key}/skills
Replace all skill categories. Sends array of category objects.

```bash
curl -X PUT http://localhost:8000/roles/ai_ml_engineer/skills \
  -H "Content-Type: application/json" \
  -d '[
    { "category": "Programming", "skills": ["Python", "SQL", "Bash"] },
    { "category": "Backend", "skills": ["FastAPI", "Django"] },
    { "category": "AI & ML", "skills": ["TensorFlow", "PyTorch"] }
  ]'
```

### PUT /roles/{key}/experience
Replace project experience entries. Each entry has bullets shown on resume.

```bash
curl -X PUT http://localhost:8000/roles/ai_ml_engineer/experience \
  -H "Content-Type: application/json" \
  -d '[
    {
      "position_index": 0,
      "client_name": "Project Alpha",
      "client_location": "Remote",
      "min_years": 2,
      "bullets": [
        "Built REST API serving 10K requests/day",
        "Integrated LLM pipeline for document processing"
      ]
    },
    {
      "position_index": 1,
      "client_name": "Project Beta",
      "client_location": "Pune",
      "min_years": 1,
      "bullets": ["Developed ETL pipeline for data migration"]
    }
  ]'
```

| Field | Type | Description |
|-------|------|-------------|
| `position_index` | int | Which company (0 = current, 1 = previous) |
| `client_name` | string | Project/client name on resume |
| `client_location` | string | Location on resume |
| `min_years` | int | Min experience years to show this project |
| `bullets` | string[] | Resume bullet points |

### PUT /roles/{key}/achievements
Replace achievements list.

```bash
curl -X PUT http://localhost:8000/roles/ai_ml_engineer/achievements \
  -H "Content-Type: application/json" \
  -d '["Reduced API latency by 40%", "Built GenAI pipeline processing 1M docs"]'
```

### PUT /roles/{key}/focus
Replace focus areas list.

```bash
curl -X PUT http://localhost:8000/roles/ai_ml_engineer/focus \
  -H "Content-Type: application/json" \
  -d '["GenAI Integration", "Backend Architecture", "Cloud Deployment"]'
```

---

## Email Sending

### POST /send-direct
**Main send endpoint.** Sends email async in background, returns immediately (~260ms). Auto-generates resume PDF if none uploaded.

```bash
# Without resume upload (auto-generates)
curl -X POST http://localhost:8000/send-direct \
  -F "to_email=hr@company.com" \
  -F "cc_emails=manager@company.com" \
  -F "hr_name=Priya" \
  -F "company_name=Google" \
  -F "role_key=ai_ml_engineer" \
  -F "experience_years=6" \
  -F "custom_subject=Application for AI/ML Engineer Position" \
  -F "custom_body=Hello Team, I am interested..." \
  -F "template_style=highlights"

# With resume upload
curl -X POST http://localhost:8000/send-direct \
  -F "to_email=hr@company.com" \
  -F "role_key=ai_ml_engineer" \
  -F "experience_years=6" \
  -F "template_style=simple" \
  -F "custom_subject=Application for AI/ML Engineer" \
  -F "custom_body=Hello Team..." \
  -F "resume_file=@/path/to/Resume.pdf"
```

| Field | Required | Type | Default | Description |
|-------|----------|------|---------|-------------|
| `to_email` | YES | string | - | Recipient email address |
| `cc_emails` | no | string | `""` | Comma-separated CC emails |
| `hr_name` | no | string | `""` | HR name (greeting: "Hi Priya,") |
| `company_name` | no | string | `""` | Company name (body: "at Google") |
| `role_key` | no | string | `"python_developer"` | Role key from `/roles` |
| `experience_years` | no | int | `4` | Years of experience |
| `custom_subject` | no | string | `""` | Email subject (auto-generated if empty) |
| `custom_body` | no | string | `""` | Email body (auto-generated if empty) |
| `template_style` | no | string | `"highlights"` | Template style key |
| `resume_file` | no | file | - | PDF/DOC file upload |

**Response:**
```json
{
  "status": "queued",
  "to": "hr@company.com",
  "cc_sent": ["manager@company.com"],
  "skipped_cc": [],
  "resume": "generated"
}
```

### POST /message-preview
Preview email subject + body before sending. Use this to see what the email will look like.

```bash
curl -X POST http://localhost:8000/message-preview \
  -H "Content-Type: application/json" \
  -d '{
    "role_key": "ai_ml_engineer",
    "hr_name": "Priya",
    "company_name": "Google",
    "experience_years": 6,
    "template_style": "highlights"
  }'
```

| Field | Required | Type | Default | Description |
|-------|----------|------|---------|-------------|
| `role_key` | YES | string | - | Role key e.g. `"ai_ml_engineer"` |
| `hr_name` | no | string | `""` | HR name for greeting |
| `company_name` | no | string | `""` | Company name |
| `experience_years` | no | int | `4` | Years of experience |
| `template_style` | no | string | `"highlights"` | Template style key |

**Response:**
```json
{
  "subject": "Application for AI/ML Engineer Position",
  "body": "Hello Team,\n\nI came across your AI/ML Engineer opening on LinkedIn..."
}
```

### GET /template-styles
List all 9 available email template styles.

```bash
curl http://localhost:8000/template-styles
```

**Response:**
```json
[
  { "key": "simple",           "label": "Simple" },
  { "key": "highlights",       "label": "With Highlights" },
  { "key": "professional",     "label": "Professional" },
  { "key": "key_highlights",   "label": "Key Highlights" },
  { "key": "formal",           "label": "Formal" },
  { "key": "direct",           "label": "Direct" },
  { "key": "linkedin_inquiry", "label": "LinkedIn Inquiry" },
  { "key": "profile_inquiry",  "label": "Profile Inquiry" },
  { "key": "role_fit",         "label": "Role Fit Check" }
]
```

**Template details:**

| Key | Label | Subject Format | Best For |
|-----|-------|----------------|----------|
| `simple` | Simple | Application for {role} Position | Quick application, mentions CTC |
| `highlights` | With Highlights | Application for {role} Position | Skill-years breakdown list |
| `professional` | Professional | {role} \| {years} Years \| {skills} | Exploring opportunities, no specific job |
| `key_highlights` | Key Highlights | {role} \| {years} Years \| {skills} | Category-wise skill showcase |
| `formal` | Formal | Application for {role} \| {years} Years | Traditional with full signature |
| `direct` | Direct | {role} \| {name} \| {years} Years | Short, to-the-point |
| `linkedin_inquiry` | LinkedIn Inquiry | Inquiry - {role} at {company} | Asking about a LinkedIn post |
| `profile_inquiry` | Profile Inquiry | {role} \| {skills} - Profile Inquiry | Checking profile fit, privacy note |
| `role_fit` | Role Fit Check | {role} \| {skills} | Quick fit check, shortest |

All templates are **dynamic** — content changes based on the selected role (AI/ML gets GenAI text, Data Engineer gets ETL text, DevOps gets CI/CD text, etc.)

### POST /validate-email
Validate an email address (syntax, typo, disposable, MX record, SMTP).

```bash
curl -X POST http://localhost:8000/validate-email \
  -H "Content-Type: application/json" \
  -d '{ "email": "hr@google.com", "skip_smtp": false }'
```

| Field | Required | Type | Default | Description |
|-------|----------|------|---------|-------------|
| `email` | YES | string | - | Email to validate |
| `skip_smtp` | no | bool | `false` | Skip SMTP check (faster) |

**Response:**
```json
{
  "valid": true,
  "email": "hr@google.com",
  "reason": "All checks passed",
  "suggestion": null,
  "checks": [
    { "name": "Syntax", "ok": true },
    { "name": "Typo", "ok": true },
    { "name": "Disposable", "ok": true },
    { "name": "MX Record", "ok": true },
    { "name": "SMTP", "ok": true }
  ]
}
```

---

## Mail Queue (Batch Sending)

Use these APIs to queue multiple emails and send them all at once.

### GET /records
List all queued email records.

```bash
curl http://localhost:8000/records
```

**Response:**
```json
[
  {
    "id": 1,
    "to_email": "hr@company.com",
    "cc_emails": "",
    "hr_name": "Priya",
    "company_name": "Google",
    "role_key": "ai_ml_engineer",
    "experience_years": 6,
    "custom_subject": "",
    "custom_body": "",
    "created_at": "2026-12-19T10:30:00"
  }
]
```

### POST /records
Add an email to the queue. Validates email before adding.

```bash
curl -X POST http://localhost:8000/records \
  -H "Content-Type: application/json" \
  -d '{
    "to_email": "hr@company.com",
    "hr_name": "Priya",
    "company_name": "Google",
    "role_key": "ai_ml_engineer",
    "experience_years": 6
  }'
```

| Field | Required | Type | Default | Description |
|-------|----------|------|---------|-------------|
| `to_email` | YES | string | - | Recipient email (validated) |
| `cc_emails` | no | string | `""` | Comma-separated CC |
| `hr_name` | no | string | `""` | HR name |
| `company_name` | no | string | `""` | Company name |
| `role_key` | no | string | `""` | Role key |
| `experience_years` | no | int | `4` | Years |
| `custom_subject` | no | string | `""` | Custom subject |
| `custom_body` | no | string | `""` | Custom body |

### PUT /records/{id}
Update a queued record. Same fields as POST.

```bash
curl -X PUT http://localhost:8000/records/1 \
  -H "Content-Type: application/json" \
  -d '{
    "to_email": "newemail@company.com",
    "role_key": "data_engineer",
    "experience_years": 5
  }'
```

### DELETE /records/{id}
Delete one queued record.

```bash
curl -X DELETE http://localhost:8000/records/1
# Response: { "detail": "Record removed" }
```

### DELETE /records
Clear all queued records.

```bash
curl -X DELETE http://localhost:8000/records
# Response: { "detail": "Cleared 5 record(s)" }
```

### PATCH /records/{id}/cc
Update CC emails on a specific record.

```bash
curl -X PATCH http://localhost:8000/records/1/cc \
  -H "Content-Type: application/json" \
  -d '{ "cc_emails": "cc1@co.com, cc2@co.com" }'
```

### POST /records/{id}/send
Send one specific queued email.

```bash
curl -X POST http://localhost:8000/records/1/send
```

**Response:**
```json
{ "sent": 1, "failed": 0, "errors": [] }
```

### POST /send-all
Send all queued emails using a single SMTP connection.

```bash
curl -X POST http://localhost:8000/send-all
```

**Response:**
```json
{
  "sent": 5,
  "failed": 1,
  "errors": [
    { "id": 3, "status": "failed", "error": "SMTP timeout" }
  ]
}
```

---

## Resumes

### GET /resume/{key}/pdf
Download auto-generated PDF resume for a role.

```bash
curl -o resume.pdf "http://localhost:8000/resume/ai_ml_engineer/pdf?experience_years=6"
```

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `experience_years` | int | `4` | Adjusts years shown on resume |

### GET /resume/{key}/latex
Download LaTeX source for a role's resume.

```bash
curl -o resume.tex "http://localhost:8000/resume/ai_ml_engineer/latex?experience_years=6"
```

### POST /resume/compile-latex
Compile raw LaTeX source into a PDF.

```bash
curl -X POST http://localhost:8000/resume/compile-latex \
  -H "Content-Type: application/json" \
  -d '{
    "latex": "\\documentclass{article}\\begin{document}Hello World\\end{document}",
    "filename": "test.pdf"
  }' \
  -o output.pdf
```

| Field | Required | Type | Default | Description |
|-------|----------|------|---------|-------------|
| `latex` | YES | string | - | Full LaTeX source code |
| `filename` | no | string | `"resume.pdf"` | Output filename |

### GET /resumes/download-all
Download all role resumes as a single ZIP file.

```bash
curl -o all_resumes.zip http://localhost:8000/resumes/download-all
```

### POST /resumes/generate
Regenerate all cached PDF resumes.

```bash
curl -X POST http://localhost:8000/resumes/generate
# Response: { "detail": "Regenerated 6 resume PDFs." }
```

### GET /resumes/status
Check how many resumes are cached and ready.

```bash
curl http://localhost:8000/resumes/status
```

**Response:**
```json
{ "total": 6, "cached": 6, "ready": true }
```

---

## File Structure

```
email-resume/
  backend/
    main.py                 # All API endpoints
    message_templates.py    # 9 email templates, role titles, domain text
    email_checker.py        # Email validation (syntax, MX, SMTP, typo)
    database.py             # SQLite (queue) + Neon PostgreSQL (roles)
    resume_templates.py     # LaTeX resume generation
    models.py               # SQLAlchemy model for mail queue
    neon_models.py          # SQLAlchemy models for Neon DB
    .env                    # SMTP credentials, DB URL
  frontend/
    pages/index.js          # Full UI (Send, Resume Builder, Settings)
    styles/globals.css      # All styles
```

---

## Error Responses

All errors return JSON with `detail` field:

```json
// 400 Bad Request
{ "detail": "Invalid email: MX record not found" }

// 404 Not Found
{ "detail": "Role not found" }

// 422 Unprocessable Entity
{ "detail": "Possible typo in email domain. Did you mean gmail.com?" }

// 500 Server Error
{ "detail": "SMTP not configured. Set SMTP_HOST, SMTP_USER, SMTP_PASSWORD in .env" }

// 502 Bad Gateway
{ "detail": "Cannot connect to mail server: Connection refused" }
```
