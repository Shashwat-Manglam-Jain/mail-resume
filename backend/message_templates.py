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
    "ai_ml_engineer": "Software Developer",
    "data_engineer": "Software Developer",
    "data_scientist": "Software Developer",
    "data_analyst_bi": "Software Developer",
    "cloud_devops_engineer": "Software Developer",
    "qa_testing": "Software Developer",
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
        "email_subject": "{role_title} | {experience_years} Years | {top_skills_short}",
        "email_body": (
            "Hello Hiring Team,\n\n"
            "I'm exploring new opportunities as a {role_title}.\n\n"
            "With {experience_years} years of experience in {top_skills}, "
            "I believe my profile could be a good fit for relevant openings.\n\n"
            "Please find my resume attached. I'd be happy to connect and "
            "discuss suitable opportunities.\n\n"
            "Regards,\n"
            "{your_name}\n"
            "{your_phone}"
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
    "highlights": {
        "label": "With Highlights",
        "email_subject": "{role_title} | {experience_years} Years | {top_skills_short}",
        "email_body": (
            "Hi,\n\n"
            "I'm reaching out regarding {role_title} opportunities{at_company}. "
            "I have {experience_years} years of experience building and "
            "maintaining production applications.\n\n"
            "Quick overview:\n\n"
            "{skill_highlights}\n\n"
            "Resume attached. Happy to chat if there's a fit.\n\n"
            "Thanks,\n"
            "{your_name}\n"
            "{your_phone}"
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

DEFAULT_STYLE = "simple"


def get_message_template(role_key: str = "", style: str = "", channel: str = "email") -> dict:
    """Return {"subject": str, "body": str} for the given style."""
    s = style if style in TEMPLATE_STYLES else DEFAULT_STYLE
    tmpl = TEMPLATE_STYLES[s]
    return {
        "subject": tmpl["email_subject"],
        "body": tmpl["email_body"],
    }
