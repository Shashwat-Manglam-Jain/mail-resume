"""
Email template styles — simple, clean templates matching professional
cold outreach patterns. Four styles: simple, formal, highlights, direct.
"""

ACTIVE_ROLE_KEYS = [
    "python_developer",
    "ai_ml_engineer",
    "data_engineer",
    "cloud_devops_engineer",
    "seo_digital_marketing",
    "software_engineer",
]

EMAIL_FRIENDLY_TITLES = {
    "python_developer": "Python Developer",
    "ai_ml_engineer": "Python Backend Developer",
    "data_engineer": "Data Engineer",
    "data_scientist": "Data Scientist",
    "data_analyst_bi": "Data Analyst",
    "cloud_devops_engineer": "DevOps Engineer",
    "qa_testing": "QA Engineer",
    "software_engineer": "Software Engineer",
    "seo_digital_marketing": "Digital Marketing Specialist",
}


def get_email_title(role_key: str, db_title: str) -> str:
    """Return a clean, human-sounding title for emails."""
    if role_key in EMAIL_FRIENDLY_TITLES:
        return EMAIL_FRIENDLY_TITLES[role_key]
    if " -- " in db_title:
        return db_title.split(" -- ")[0]
    return db_title

TEMPLATE_STYLES = {
    "simple": {
        "label": "Simple",
        "email_subject": "Application for {role_title} Position",
        "email_body": (
            "Hello Team,\n\n"
            "I came across your requirement for a {role_title}{at_company} "
            "on LinkedIn and I am interested in the opportunity.\n\n"
            "I have {experience_years}+ years of experience as a {role_title}, "
            "along with good knowledge of frameworks such as "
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
            "I have {experience_years}+ years of experience in backend "
            "development, primarily working with {top_skills_short}.\n\n"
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
    "formal": {
        "label": "Formal",
        "email_subject": "Application for {role_title} | {experience_years} Years of Experience",
        "email_body": (
            "Dear Hiring Team,\n\n"
            "I hope you are doing well.\n\n"
            "I am sharing my resume for suitable {role_title} "
            "opportunities{at_company}. I have around {experience_years} years "
            "of experience in software development, with expertise in "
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
            "With {experience_years} years of experience in {top_skills}, "
            "I've been building production systems and I'm actively looking "
            "for the right opportunity.\n\n"
            "I've attached my resume. If there's a fit, I'd appreciate the "
            "opportunity to discuss further.\n\n"
            "Best regards,\n"
            "{your_name}\n"
            "{your_email} | {your_phone}"
        ),
    },
}

STYLE_OPTIONS = [
    {"key": k, "label": v["label"]} for k, v in TEMPLATE_STYLES.items()
]

DEFAULT_STYLE = "highlights"


def get_message_template(role_key: str = "", style: str = "", channel: str = "email") -> dict:
    """Return {"subject": str, "body": str} for the given style."""
    s = style if style in TEMPLATE_STYLES else DEFAULT_STYLE
    tmpl = TEMPLATE_STYLES[s]
    return {
        "subject": tmpl["email_subject"],
        "body": tmpl["email_body"],
    }
