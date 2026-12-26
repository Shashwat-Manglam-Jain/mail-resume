"""
Email template styles — dynamic templates that adapt content
based on the selected role. Nine styles available.
"""

ACTIVE_ROLE_KEYS = [
    "python_developer",
    "ai_ml_data_science",
    "data_engineer",
    "cloud_devops_engineer",
    "software_engineer",
    "software_tester_qa",
    "frontend_developer",
    "backend_engineer",
    "full_stack_developer",
    "react_native_developer",
    "seo_digital_marketing",
    "data_analytics",
]

EMAIL_FRIENDLY_TITLES = {
    "python_developer": "Python Developer",
    "ai_ml_data_science": "AI/ML & Data Science Engineer",
    "data_engineer": "Data Engineer",
    "data_analyst_bi": "Data Analyst",
    "cloud_devops_engineer": "DevOps Engineer",
    "software_tester_qa": "QA Engineer",
    "frontend_developer": "Frontend Developer",
    "backend_engineer": "Backend Developer",
    "full_stack_developer": "Full-Stack Python Developer",
    "react_native_developer": "React Native Developer",
    "software_engineer": "Software Engineer",
    "seo_digital_marketing": "Digital Marketing Specialist",
    "data_analytics": "Data Analyst",
}

ROLE_DOMAIN_TEXT = {
    "python_developer": (
        "Python development, REST API engineering, and backend services"
    ),
    "ai_ml_data_science": (
        "AI/ML engineering, GenAI/LLM systems, data science, "
        "statistical modeling, and production ML pipelines"
    ),
    "data_engineer": (
        "data engineering, ETL pipelines, PySpark/data processing, "
        "and cloud data services"
    ),
    "data_analyst_bi": (
        "data analysis, business intelligence, reporting, "
        "and dashboard development"
    ),
    "cloud_devops_engineer": (
        "cloud infrastructure, CI/CD pipelines, containerization, "
        "and DevOps automation"
    ),
    "software_tester_qa": (
        "test automation, QA engineering, Selenium, Playwright, "
        "PyTest, and CI/CD testing pipelines"
    ),
    "frontend_developer": (
        "frontend development, React, Next.js, TypeScript, "
        "responsive UI, and modern JavaScript frameworks"
    ),
    "backend_engineer": (
        "backend development, Node.js, Django, FastAPI, REST APIs, "
        "microservices, and database design"
    ),
    "full_stack_developer": (
        "full-stack Python development, React/Next.js frontend, "
        "FastAPI/Django backend, and cloud deployment"
    ),
    "react_native_developer": (
        "mobile app development, React Native, cross-platform iOS/Android, "
        "and JavaScript/TypeScript engineering"
    ),
    "software_engineer": (
        "software development, system design, and building "
        "scalable applications"
    ),
    "seo_digital_marketing": (
        "digital marketing, SEO optimization, content strategy, "
        "and analytics"
    ),
    "data_analytics": (
        "data analytics, business intelligence, data visualization, "
        "statistical analysis, and dashboard development"
    ),
}

ROLE_SUMMARY_TEXT = {
    "python_developer": (
        "building and maintaining scalable backend services, "
        "REST APIs, and Python-based applications"
    ),
    "ai_ml_data_science": (
        "building AI/ML solutions, GenAI/LLM systems, predictive models, "
        "and deploying data science pipelines to production"
    ),
    "data_engineer": (
        "designing and maintaining data pipelines, ETL workflows, "
        "and cloud-based data infrastructure"
    ),
    "data_analyst_bi": (
        "data analysis, dashboard development, and "
        "business intelligence reporting"
    ),
    "cloud_devops_engineer": (
        "managing cloud infrastructure, CI/CD pipelines, "
        "and container orchestration"
    ),
    "software_tester_qa": (
        "test automation using PyTest, Selenium, and Playwright, "
        "API testing, and building CI/CD test pipelines"
    ),
    "frontend_developer": (
        "building responsive web applications with React, Next.js, "
        "and modern JavaScript/TypeScript frameworks"
    ),
    "backend_engineer": (
        "building scalable backend services with Node.js, Django, "
        "FastAPI, REST APIs, and microservice architectures"
    ),
    "full_stack_developer": (
        "building end-to-end web applications with Python backend "
        "(FastAPI/Django) and React/Next.js frontend"
    ),
    "react_native_developer": (
        "building cross-platform mobile apps with React Native, "
        "Expo, and native iOS/Android integrations"
    ),
    "software_engineer": (
        "designing and maintaining scalable applications, "
        "REST APIs, and production systems"
    ),
    "seo_digital_marketing": (
        "SEO optimization, content marketing, and "
        "digital campaign management"
    ),
    "data_analytics": (
        "data analysis, business intelligence, dashboard development, "
        "and statistical analysis with Python and SQL"
    ),
}

DEFAULT_DOMAIN = "software development and modern technologies"
DEFAULT_SUMMARY = "building and maintaining scalable applications and production systems"


def get_email_title(role_key: str, db_title: str) -> str:
    """Return a clean, human-sounding title for emails."""
    if role_key in EMAIL_FRIENDLY_TITLES:
        return EMAIL_FRIENDLY_TITLES[role_key]
    if " -- " in db_title:
        return db_title.split(" -- ")[0]
    return db_title


def get_role_domain(role_key: str) -> str:
    return ROLE_DOMAIN_TEXT.get(role_key, DEFAULT_DOMAIN)


def get_role_summary(role_key: str) -> str:
    return ROLE_SUMMARY_TEXT.get(role_key, DEFAULT_SUMMARY)


TEMPLATE_STYLES = {
    "simple": {
        "label": "Simple",
        "email_subject": "Application for {role_title} Position",
        "email_body": (
            "Hello Team,\n\n"
            "I came across your requirement for a {role_title}{at_company} "
            "on LinkedIn and I am interested in the opportunity.\n\n"
            "I have {experience_years}+ years of experience in "
            "{role_domain}, along with good knowledge of "
            "{top_skills_short}. I am open to remote opportunities and "
            "available to join immediately.\n\n"
            "Please find my CV attached for your review. Let me know when "
            "we can connect to discuss the role and further details, "
            "including CTC.\n\n"
            "Looking forward to hearing from you."
        ),
    },
    "highlights": {
        "label": "With Highlights",
        "email_subject": "Application for {role_title} Position",
        "email_body": (
            "Hello Team,\n\n"
            "I came across your {role_title} opening on LinkedIn and would "
            "like to express my interest in the opportunity.\n\n"
            "I have {experience_years}+ years of experience in "
            "{role_domain}, primarily working with {top_skills_short}.\n\n"
            "Here is a quick overview of my experience:\n\n"
            "{skill_highlights}\n\n"
            "I am currently open to remote opportunities and available to "
            "join immediately.\n\n"
            "Please find my resume attached for your review. I would be "
            "happy to connect and discuss the role, along with the "
            "compensation details (CTC), at your convenience.\n\n"
            "Looking forward to hearing from you.\n\n"
            "Best regards,\n"
            "{your_name}"
        ),
    },
    "professional": {
        "label": "Professional",
        "email_subject": "{role_title} | {experience_years} Years | {top_skills_short}",
        "email_body": (
            "Hello Hiring Team,\n\n"
            "I'm exploring new opportunities as a {role_title}.\n\n"
            "With {experience_years} years of experience in "
            "{role_domain}, working with {top_skills}, "
            "I believe my profile could be a good fit for relevant "
            "openings.\n\n"
            "Please find my resume attached. I'd be happy to connect and "
            "discuss suitable opportunities.\n\n"
            "Regards,\n"
            "{your_name}\n"
            "{your_phone}"
        ),
    },
    "key_highlights": {
        "label": "Key Highlights",
        "email_subject": "{role_title} | {experience_years} Years | {top_skills_short}",
        "email_body": (
            "Hi,\n\n"
            "I hope you are doing well.\n\n"
            "I am reaching out to express my interest in {role_title} "
            "opportunities{at_company}. I bring around {experience_years} "
            "years of experience in {role_summary}.\n\n"
            "Key Highlights of My Profile:\n\n"
            "{category_highlights}\n\n"
            "I have attached my updated resume for your review. I would "
            "welcome the opportunity to discuss how my background aligns "
            "with your team's needs.\n\n"
            "Thank you for your time and consideration.\n\n"
            "Best regards,\n"
            "{your_name}\n"
            "{role_title}\n"
            "{your_phone} | {your_email}"
        ),
    },
    "formal": {
        "label": "Formal",
        "email_subject": "Application for {role_title} | {experience_years} Years of Experience",
        "email_body": (
            "Dear Hiring Team,\n\n"
            "I hope you are doing well.\n\n"
            "I am sharing my resume for suitable {role_title} "
            "opportunities{at_company}. I have around {experience_years} years "
            "of experience in {role_domain}, with expertise in "
            "{top_skills}.\n\n"
            "I would appreciate it if you could review my profile and "
            "consider me for any relevant openings.\n\n"
            "Please find my updated resume attached for your reference.\n\n"
            "Looking forward to hearing from you.\n\n"
            "Best regards,\n"
            "{your_name}\n"
            "{role_title}\n"
            "{your_phone}\n"
            "{your_email}"
        ),
    },
    "direct": {
        "label": "Direct",
        "email_subject": "{role_title} | {your_name} | {experience_years} Years",
        "email_body": (
            "{greeting}\n\n"
            "I came across the {role_title} position{at_company} and I'm "
            "interested in applying.\n\n"
            "With {experience_years} years of experience in "
            "{role_domain}, working with {top_skills}, "
            "I've been building production systems and I'm actively looking "
            "for the right opportunity.\n\n"
            "I've attached my resume. If there's a fit, I'd appreciate the "
            "opportunity to discuss further.\n\n"
            "Best regards,\n"
            "{your_name}\n"
            "{your_email} | {your_phone}"
        ),
    },
    "linkedin_inquiry": {
        "label": "LinkedIn Inquiry",
        "email_subject": "Inquiry – {role_title}{at_company}",
        "email_body": (
            "{greeting}\n\n"
            "I came across your LinkedIn post about the {role_title} "
            "opportunity{at_company} and would like to learn more.\n\n"
            "I have around {experience_years} years of experience in "
            "{role_domain}. My experience includes {top_skills}.\n\n"
            "Could you please share the detailed job description, "
            "company/project profile, and information about the application "
            "process? I would also appreciate clarification on the required "
            "hands-on experience, as well as the expected task "
            "availability.\n\n"
            "If my background is a potential fit, I would be happy to share "
            "my resume for your review.\n\n"
            "Best regards,\n"
            "{your_name}\n"
            "{your_role_title}\n"
            "{your_phone}\n"
            "{your_email}"
        ),
    },
    "profile_inquiry": {
        "label": "Profile Inquiry",
        "email_subject": "{role_title} | {top_skills_short} – Profile Inquiry",
        "email_body": (
            "{greeting}\n\n"
            "I'm interested in the {role_title} opportunity{at_company}. "
            "I have {experience_years}+ years of experience in "
            "{role_domain}, working with {top_skills}.\n\n"
            "I can share my resume if the profile may be relevant. For "
            "privacy, I would prefer to provide personal documents only "
            "through a verified, secure onboarding process after the "
            "opportunity and employer are validated.\n\n"
            "Regards,\n"
            "{your_name}"
        ),
    },
    "role_fit": {
        "label": "Role Fit Check",
        "email_subject": "{role_title} | {top_skills_short}",
        "email_body": (
            "{greeting}\n\n"
            "I'm interested in the {role_title} opportunity{at_company}. "
            "I have {experience_years}+ years of experience in "
            "{role_domain}, working with {top_skills_short}.\n\n"
            "I'd be happy to share my profile if there is a fit.\n\n"
            "Regards,\n"
            "{your_name}"
        ),
    },
}

STYLE_OPTIONS = [
    {"key": k, "label": v["label"]} for k, v in TEMPLATE_STYLES.items()
]

DEFAULT_STYLE = "highlights"


def get_message_template(style: str = "") -> dict:
    """Return {"subject": str, "body": str} for the given style."""
    s = style if style in TEMPLATE_STYLES else DEFAULT_STYLE
    tmpl = TEMPLATE_STYLES[s]
    return {
        "subject": tmpl["email_subject"],
        "body": tmpl["email_body"],
    }
