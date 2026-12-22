"""One-time script to update role skills to Saharsh format (10-12 categories)."""
import os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv
load_dotenv()

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from neon_models import Role, RoleSkill

url = os.environ["NEON_DATABASE_URL"]
if url.startswith("postgresql://"):
    url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
engine = create_engine(url, connect_args={"connect_timeout": 30}, pool_pre_ping=True)
Session = sessionmaker(bind=engine)
db = Session()

SKILLS_DATA = {
    "data_scientist": [
        ("Languages", ["Python", "SQL", "R", "Bash"]),
        ("Python / ML", ["NumPy", "Pandas", "Scikit-learn", "SciPy", "Type Hints", "Generators", "Decorators"]),
        ("ML/DL Frameworks", ["TensorFlow", "PyTorch", "Keras", "XGBoost", "LightGBM", "Hugging Face"]),
        ("Data Analysis", ["Pandas", "NumPy", "Matplotlib", "Seaborn", "Plotly", "Jupyter Notebooks", "Statistical Analysis"]),
        ("NLP / AI", ["NLTK", "SpaCy", "Transformers", "LLMs", "LangChain", "RAG", "Prompt Engineering"]),
        ("Databases", ["PostgreSQL", "MySQL", "MongoDB", "Redis", "BigQuery", "Snowflake"]),
        ("Cloud / MLOps", ["AWS SageMaker", "EC2", "S3", "Lambda", "GCP Vertex AI", "MLflow", "Docker"]),
        ("Data Engineering", ["PySpark", "Airflow", "ETL Pipelines", "Data Warehousing", "dbt"]),
        ("Visualization", ["Tableau", "Power BI", "Matplotlib", "Seaborn", "Plotly", "Streamlit"]),
        ("DevOps", ["Docker", "Git", "CI/CD", "GitHub Actions", "MLflow", "Model Versioning"]),
        ("Testing", ["PyTest", "Unit Testing", "Model Validation", "A/B Testing", "Cross-Validation"]),
        ("Systems", ["Linux", "Windows", "Jupyter", "VS Code", "Cloud Computing"]),
    ],
    "software_tester_qa": [
        ("Languages", ["Python", "SQL", "JavaScript", "Bash"]),
        ("Testing Frameworks", ["PyTest", "Selenium", "Playwright", "Robot Framework", "Cypress", "BDD/Gherkin"]),
        ("Test Automation", ["Selenium WebDriver", "Playwright", "Appium", "API Testing", "Load Testing", "PyAutoGUI"]),
        ("API Testing", ["Postman", "REST APIs", "GraphQL Testing", "Request Validation", "API Mocking"]),
        ("Performance Testing", ["JMeter", "Locust", "Load Testing", "Stress Testing", "Performance Monitoring"]),
        ("CI/CD Testing", ["GitHub Actions", "Jenkins", "SonarQube", "Code Coverage", "Test Pipelines"]),
        ("Python Testing", ["PyTest", "unittest", "Mock", "Fixtures", "Parametrize", "Coverage.py"]),
        ("Databases", ["PostgreSQL", "MySQL", "MongoDB", "Redis", "SQL Testing", "Data Validation"]),
        ("DevOps", ["Docker", "Git", "CI/CD", "GitHub Actions", "Test Environments", "Container Testing"]),
        ("BDD / Quality", ["BDD", "Gherkin", "Cucumber", "Test Planning", "Test Strategy", "JIRA"]),
        ("Cloud Testing", ["AWS Testing", "Cloud Test Infrastructure", "Cross-browser Testing"]),
        ("Systems", ["Linux", "Windows", "Chrome DevTools", "Debugging", "Logging"]),
    ],
    "backend_engineer": [
        ("Languages", ["Python", "JavaScript", "TypeScript", "SQL", "Bash"]),
        ("Python", ["Advanced Python", "AsyncIO", "Concurrency", "Multithreading", "Type Hints", "Pydantic", "Decorators"]),
        ("Frameworks", ["FastAPI", "Django", "Django REST Framework", "Flask", "Node.js", "Express.js", "NestJS"]),
        ("API / Integration", ["REST APIs", "GraphQL", "WebSockets", "Microservices", "API Gateway", "Authentication", "Event-Driven"]),
        ("Node.js", ["Express.js", "NestJS", "TypeORM", "Prisma", "Socket.io", "Middleware"]),
        ("Databases", ["PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLAlchemy", "Prisma", "Query Optimization"]),
        ("AWS", ["AWS Lambda", "EC2", "S3", "API Gateway", "SNS", "SQS", "CloudWatch", "Serverless"]),
        ("DevOps", ["Docker", "CI/CD", "GitHub Actions", "Nginx", "PM2", "Deployment Automation", "Git"]),
        ("Testing", ["PyTest", "Jest", "Mocha", "Unit Testing", "Integration Testing", "API Testing"]),
        ("Python Libraries", ["Pydantic", "SQLAlchemy", "Celery", "Requests", "AsyncIO Libraries", "Alembic"]),
        ("Observability", ["Logging", "Metrics", "Application Monitoring", "CloudWatch", "Debugging"]),
        ("Systems", ["Linux", "Windows", "Networking", "Cron Jobs", "Process Management"]),
    ],
    "full_stack_developer": [
        ("Languages", ["Python", "JavaScript", "TypeScript", "SQL", "HTML", "CSS", "Bash"]),
        ("Python", ["Advanced Python", "AsyncIO", "Type Hints", "Pydantic", "Decorators", "Context Managers"]),
        ("Backend Frameworks", ["FastAPI", "Django", "Django REST Framework", "Flask"]),
        ("Frontend", ["React", "Next.js", "Vue.js", "HTML5", "CSS3", "Tailwind CSS", "JavaScript ES6+"]),
        ("API / Integration", ["REST APIs", "GraphQL", "WebSockets", "Microservices", "API Gateway", "Authentication"]),
        ("Databases", ["PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLAlchemy", "Query Optimization"]),
        ("AWS", ["AWS Lambda", "EC2", "S3", "API Gateway", "CloudWatch", "IAM", "Serverless"]),
        ("DevOps", ["Docker", "CI/CD", "GitHub Actions", "Nginx", "Vercel", "Deployment Automation", "Git"]),
        ("Testing", ["PyTest", "Jest", "Selenium", "Playwright", "Unit Testing", "Integration Testing"]),
        ("Python Libraries", ["Pydantic", "SQLAlchemy", "Celery", "Pandas", "Requests", "AsyncIO Libraries"]),
        ("UI / UX", ["Responsive Design", "Material UI", "Bootstrap", "Figma", "Accessibility"]),
        ("Systems", ["Linux", "Windows", "VS Code", "Networking", "Cron Jobs"]),
    ],
    "frontend_developer": [
        ("Languages", ["JavaScript", "TypeScript", "HTML", "CSS", "Python", "SQL"]),
        ("Frameworks", ["React", "Next.js", "Vue.js", "Angular", "Nuxt.js", "Svelte"]),
        ("Styling", ["CSS3", "Tailwind CSS", "SCSS/SASS", "Material UI", "Bootstrap", "Styled Components"]),
        ("State Management", ["Redux", "Zustand", "Context API", "Vuex", "Pinia", "React Query"]),
        ("Build Tools", ["Webpack", "Vite", "Babel", "ESLint", "Prettier", "npm/yarn"]),
        ("API Integration", ["REST APIs", "GraphQL", "Axios", "Fetch API", "WebSockets", "React Query"]),
        ("Testing", ["Jest", "React Testing Library", "Cypress", "Playwright", "Storybook", "E2E Testing"]),
        ("Performance", ["Lighthouse", "Web Vitals", "Code Splitting", "Lazy Loading", "SEO", "SSR/SSG"]),
        ("DevOps", ["Docker", "CI/CD", "GitHub Actions", "Vercel", "Netlify", "Git"]),
        ("UI / UX", ["Responsive Design", "Accessibility (WCAG)", "Figma", "Cross-browser Compatibility"]),
        ("Mobile", ["React Native", "Progressive Web Apps", "Responsive Design"]),
        ("Systems", ["Linux", "Windows", "Chrome DevTools", "VS Code", "Browser APIs"]),
    ],
}

for role_key, categories in SKILLS_DATA.items():
    role = db.query(Role).filter(Role.key == role_key).first()
    if not role:
        print(f"SKIP {role_key}: role not found")
        continue

    db.query(RoleSkill).filter(RoleSkill.role_id == role.id).delete()

    for i, (cat, skills) in enumerate(categories):
        db.add(RoleSkill(role_id=role.id, category=cat, skills=skills, sort_order=i))

    db.commit()
    count = db.query(RoleSkill).filter(RoleSkill.role_id == role.id).count()
    print(f"OK {role_key}: {count} categories")

db.close()
print("Done!")
