"""
resume_templates.py — Role-specific resume data and generators.

All role data lives in the Neon PostgreSQL database. This module exposes
two generators and lookup helpers:

    generate_pdf_resume(role_key, profile, db) -> bytes   (ATS-friendly PDF)
    make_latex_resume(template, basics)        -> str      (LaTeX source)

Profile dict (loaded from DB / .env by main.py):
    name, email, phone, location, linkedin, github, portfolio,
    education, graduation_year

Public helpers:
    list_templates(db)          -> summary list of all roles
    get_template(role_key, db)  -> full template dict or None
"""

from fpdf import FPDF


ROLE_PROJECTS = {
    "python_developer": [
        {
            "name": "Microservices Resume Automation Platform",
            "tech": "Python 3.12, FastAPI, AsyncIO, Pydantic v2, PostgreSQL, Redis, Celery, Docker, REST API, TypeScript",
            "bullets": [
                "Architected event-driven microservices platform with FastAPI and AsyncIO handling 5K+ daily API requests, Celery task queues for async PDF generation, and Redis caching reducing response latency by 40%.",
                "Implemented SQLAlchemy 2.0 ORM with Alembic migrations, Pydantic v2 data validation, JWT authentication, and OpenAPI documentation serving 15+ REST API endpoints with 99.9% uptime.",
            ],
        },
        {
            "name": "LLM-Integrated Data Processing Pipeline",
            "tech": "Python 3.12, FastAPI, LangChain, OpenAI API, Kafka, Redis, Docker, AWS Lambda, OpenTelemetry",
            "bullets": [
                "Built AI-powered data processing pipeline integrating LLM APIs (OpenAI, Groq) with RAG retrieval for intelligent document parsing, processing 500K+ records daily with 95% extraction accuracy.",
                "Deployed serverless functions on AWS Lambda with Kafka event streaming, Redis caching, and OpenTelemetry distributed tracing; reduced processing costs by 35% while improving throughput by 60%.",
            ],
        },
        {
            "name": "Infrastructure as Code Automation Toolkit",
            "tech": "Terraform, Docker, Kubernetes, AWS (ECS, EC2, RDS, S3), GitHub Actions, Prometheus, Grafana",
            "bullets": [
                "Automated provisioning of multi-environment AWS infrastructure (VPC, ECS, RDS, S3) using Terraform modules with CI/CD integration via GitHub Actions and policy-as-code compliance validation.",
                "Reduced deployment time from 2 days to 30 minutes; implemented blue-green deployments on ECS with Prometheus health monitoring, Grafana dashboards, and automated rollback, cutting production incidents by 45%.",
            ],
        },
        {
            "name": "Distributed Task Queue with Observability Stack",
            "tech": "FastAPI, Celery, Redis, PostgreSQL, WebSocket, Prometheus, OpenTelemetry, Grafana, gRPC",
            "bullets": [
                "Built horizontally scalable distributed task queue handling 10K+ tasks/hour with priority scheduling, dead-letter queues, retry logic, gRPC inter-service calls, and real-time WebSocket progress tracking.",
                "Integrated OpenTelemetry distributed tracing and Prometheus metrics; Grafana dashboards enabled proactive bottleneck detection, improving system throughput by 35%.",
            ],
        },
    ],
    "software_engineer": [
        {
            "name": "Cloud-Native Resume Builder & Email Platform",
            "tech": "Python, FastAPI, React, TypeScript, PostgreSQL, Docker, Kubernetes, REST API, CI/CD, Prometheus",
            "bullets": [
                "Designed and deployed cloud-native microservices architecture with FastAPI backend, React/TypeScript frontend, and PostgreSQL; containerized with Docker and orchestrated on Kubernetes with zero-downtime deployments.",
                "Implemented system design patterns including circuit breaker, rate limiting, and event-driven messaging via Kafka; achieved 99.9% API uptime serving 5K+ daily requests with sub-200ms p95 latency.",
            ],
        },
        {
            "name": "Scalable REST API Framework with gRPC Services",
            "tech": "Python, FastAPI, gRPC, Docker, PostgreSQL, MongoDB, OpenAPI, GitHub Actions, OpenTelemetry",
            "bullets": [
                "Built CLI tool generating production-ready microservice scaffolds with CRUD endpoints, database migrations (PostgreSQL/MongoDB), gRPC service definitions, and OpenAPI documentation.",
                "Adopted by 3 engineering teams; reduced new service bootstrap time from 3 days to 2 hours with standardized code review, TDD test suites, and CI/CD pipeline templates via GitHub Actions.",
            ],
        },
        {
            "name": "Zero-Downtime CI/CD Deployment Pipeline",
            "tech": "GitHub Actions, Docker, AWS ECS/EKS, Terraform, Prometheus, Grafana, OpenTelemetry, Kafka",
            "bullets": [
                "Architected end-to-end CI/CD pipeline with automated unit/integration testing, container security scanning, and blue-green deployments to AWS ECS with health-check-based auto-rollback.",
                "Reduced release cycle from 2 days to 30 minutes; integrated Prometheus metrics, OpenTelemetry tracing, and Grafana dashboards for deployment monitoring, achieving zero failed deployments over 6 months.",
            ],
        },
    ],
    "ai_ml_data_science": [
        {
            "name": "Enterprise RAG Document Q&A with Multi-Agent AI",
            "tech": "LangChain, LlamaIndex, Pinecone, Weaviate, pgvector, FastAPI, OpenAI, Python, Docker",
            "bullets": [
                "Built retrieval-augmented generation (RAG) pipeline with multi-agent orchestration indexing 10K+ documents using semantic chunking, vector embeddings (Pinecone, Weaviate, pgvector), and hybrid search combining dense retrieval with BM25 reranking.",
                "Deployed production RAG API on FastAPI with prompt engineering guardrails, LLM evaluation metrics, and multi-agent systems for task decomposition; achieved 92% answer accuracy with source citations.",
            ],
        },
        {
            "name": "ML-Powered Churn Prediction with MLOps Pipeline",
            "tech": "XGBoost, Scikit-learn, TensorFlow, FastAPI, MLflow, Kubeflow, Feature Store, A/B Testing, Python",
            "bullets": [
                "Developed end-to-end ML pipeline with feature engineering (50+ features), model training (XGBoost, LightGBM, TensorFlow), hyperparameter tuning, and real-time scoring API serving predictions for 50K+ users.",
                "Implemented MLflow experiment tracking, Kubeflow pipeline orchestration, feature store integration, and A/B testing framework for model comparison; reduced customer churn by 18% within first quarter.",
            ],
        },
        {
            "name": "LLM Fine-Tuning & Inference Service",
            "tech": "PyTorch, Hugging Face Transformers, LoRA/PEFT, vLLM, FastAPI, Docker, Kubernetes, Chroma",
            "bullets": [
                "Fine-tuned transformer models using LoRA/PEFT on domain-specific data with Chroma vector store achieving 94% accuracy; deployed with vLLM serving and Redis caching, handling 5K+ requests/minute with batch inference.",
                "Containerized with Docker, orchestrated on Kubernetes with auto-scaling; implemented model versioning, A/B testing, prompt engineering optimization, and Weights & Biases experiment tracking.",
            ],
        },
        {
            "name": "Multi-Agent AI System with MLOps Framework",
            "tech": "LangChain, MLflow, PyTorch, TensorFlow, Airflow, AWS SageMaker, TorchServe, Datadog, Python",
            "bullets": [
                "Architected multi-agent AI system with LangChain agent orchestration, tool-use capabilities, prompt engineering, and memory management; integrated with MLflow tracking and Airflow pipeline scheduling.",
                "Implemented data drift detection, model performance monitoring with Datadog metrics, and automated retraining triggers; reduced model deployment time from 2 weeks to 4 hours.",
            ],
        },
    ],
    "data_engineer": [
        {
            "name": "Real-Time Streaming Data Lakehouse Platform",
            "tech": "Apache Kafka, PySpark, Delta Lake, Apache Iceberg, Databricks, Airflow, AWS (S3, EMR), Great Expectations",
            "bullets": [
                "Architected real-time data ingestion pipeline processing 1M+ events/day using Kafka, Spark Streaming, Delta Lake, and Databricks with exactly-once semantics, schema evolution, and Apache Iceberg table format.",
                "Implemented data quality validation with Great Expectations, data lineage tracking, and Datadog monitoring dashboards tracking pipeline SLAs and data freshness; reduced data incidents by 75%.",
            ],
        },
        {
            "name": "Automated Data Quality & Governance Framework",
            "tech": "Great Expectations, dbt, Python, SQL, PostgreSQL, Snowflake, Slack API, CI/CD, Data Governance",
            "bullets": [
                "Developed automated data validation framework with Great Expectations for schema enforcement, statistical anomaly detection, data governance policies, and dbt data tests across 50+ data sources in Snowflake.",
                "Reduced data quality incidents by 80% with CI/CD-integrated validation hooks and data lineage tracking; automated reconciliation jobs and Slack alerting cut incident response time from hours to minutes.",
            ],
        },
        {
            "name": "ELT Orchestration & Cloud Data Warehouse Platform",
            "tech": "Airflow, dbt, Snowflake, BigQuery, SQL, Python, Terraform, Apache Iceberg, Docker, Databricks",
            "bullets": [
                "Designed modular ELT framework with Airflow DAG orchestration, dbt transformations, incremental loads, data modeling best practices, and data governance standards across Snowflake and BigQuery warehouses.",
                "Built self-service data pipeline provisioning for 20+ analysts with templated DAGs, dbt packages, and configuration-driven transformations; reduced new pipeline setup from 5 days to 2 hours.",
            ],
        },
    ],
    "full_stack_developer": [
        {
            "name": "Full-Stack Resume Automation Platform",
            "tech": "Next.js 15 App Router, FastAPI, TypeScript, PostgreSQL, Redis, Docker, Tailwind CSS, TanStack Query",
            "bullets": [
                "Architected full-stack application with Next.js 15 App Router (React Server Components) frontend, FastAPI REST API backend, PostgreSQL database, and Redis caching; deployed with Docker Compose and GitHub Actions CI/CD.",
                "Implemented JWT authentication, responsive UI with Tailwind CSS, TanStack Query data fetching, Zustand state management, real-time form validation, and PDF generation engine; handles 5K+ daily requests with 99.9% uptime.",
            ],
        },
        {
            "name": "Real-Time Collaboration Platform",
            "tech": "Next.js 15, TypeScript, FastAPI, WebSocket, Redis, PostgreSQL, Kubernetes, Zustand, Playwright",
            "bullets": [
                "Built multi-user collaborative workspace with real-time document editing, WebSocket-powered chat, and Kanban task management supporting 500+ concurrent users with Zustand state management and TanStack Query.",
                "Deployed on Kubernetes with Redis pub/sub for horizontal scaling, PostgreSQL for persistence, Prometheus monitoring, and Playwright E2E tests; achieved sub-100ms message delivery latency.",
            ],
        },
        {
            "name": "E-Commerce Marketplace with GraphQL API",
            "tech": "Next.js 15, TypeScript, FastAPI, GraphQL, Stripe, AWS S3, PostgreSQL, Tailwind CSS, Playwright",
            "bullets": [
                "Developed multi-vendor marketplace with product catalog, faceted search, shopping cart, and Stripe payment integration using FastAPI backend with GraphQL API and Next.js 15 App Router frontend with Server Components.",
                "Built responsive React frontend with Tailwind CSS and Playwright E2E tests, implemented Elasticsearch product search, and optimized SQLAlchemy queries handling 10K+ products and 1K+ daily orders.",
            ],
        },
    ],
    "backend_engineer": [
        {
            "name": "API Gateway & Microservices Mesh",
            "tech": "FastAPI, gRPC, Kafka, Redis, PostgreSQL, Docker, Kubernetes, Nginx, Prometheus, OpenTelemetry",
            "bullets": [
                "Designed centralized API gateway with JWT authentication, rate limiting, circuit breaker pattern, and request routing for 15+ microservices using FastAPI, Nginx reverse proxy, and gRPC inter-service communication.",
                "Processes 50K+ requests/minute with sub-10ms routing overhead; integrated Prometheus metrics, OpenTelemetry distributed tracing, and Grafana dashboards for real-time observability.",
            ],
        },
        {
            "name": "Event-Driven Notification Microservice",
            "tech": "FastAPI, Kafka, Redis, PostgreSQL, Docker, Kubernetes, Celery, OpenTelemetry, Node.js, Express.js",
            "bullets": [
                "Architected event-driven notification microservice supporting email, SMS, push, and webhook delivery with Kafka event streaming, Node.js/Express.js workers, template management, and delivery tracking.",
                "Handles 100K+ notifications/day with priority queuing, retry logic with exponential backoff, and per-channel rate limiting; deployed on Kubernetes with horizontal pod autoscaling.",
            ],
        },
        {
            "name": "Distributed Job Scheduler with High Availability",
            "tech": "Python, Celery, Redis, FastAPI, PostgreSQL, Prometheus, OpenTelemetry, Kubernetes, Grafana",
            "bullets": [
                "Built horizontally scalable distributed job scheduler with cron scheduling, dependency chains, dead-letter queues, and WebSocket-based real-time progress monitoring on Kubernetes.",
                "Supports 10K+ scheduled jobs with automatic failover and leader election; OpenTelemetry tracing and Prometheus metrics with Grafana dashboards enabled proactive performance optimization reducing job failures by 60%.",
            ],
        },
    ],
    "cloud_devops_engineer": [
        {
            "name": "Internal Developer Platform with IaC",
            "tech": "Terraform, Kubernetes, AWS (ECS, EKS, RDS, S3, IAM), Docker, Helm, Packer, Python, Platform Engineering",
            "bullets": [
                "Architected Internal Developer Platform (IDP) with self-service Terraform modules provisioning multi-environment AWS infrastructure (VPC, ECS, EKS, RDS, S3) and Helm-based Kubernetes deployments with DevSecOps security scanning.",
                "Reduced environment provisioning from 2 days to 30 minutes with platform engineering self-service templates; implemented policy-as-code compliance validation with automated drift detection and SRE practices.",
            ],
        },
        {
            "name": "GitOps CI/CD Pipeline with Canary Deployments",
            "tech": "Argo CD, Flux CD, Kubernetes, Helm, GitHub Actions, Prometheus, Grafana, HashiCorp Vault, OpenTelemetry",
            "bullets": [
                "Implemented GitOps-based deployment pipeline with Argo CD and Flux CD, automated canary releases with progressive traffic shifting, and auto-rollback on SLO/SLI violations using Prometheus alerting.",
                "Manages 20+ microservice deployments on Kubernetes with Helm charts, Vault secrets management, Slack approval gates, and full audit trail; achieved zero-downtime deployments for 12+ months.",
            ],
        },
        {
            "name": "Observability & SRE Platform Engineering Stack",
            "tech": "Prometheus, Grafana, OpenTelemetry, ELK Stack, Datadog, PagerDuty, Python, Terraform",
            "bullets": [
                "Built centralized observability platform with Prometheus metrics, OpenTelemetry distributed tracing, Grafana dashboards, ELK Stack log aggregation, and Datadog APM across 30+ services with DevSecOps security scanning.",
                "Automated incident detection with PagerDuty alerting and SRE runbooks; reduced MTTR from 45 to 12 minutes and established SLO/SLI targets achieving 99.95% platform reliability.",
            ],
        },
    ],
    "software_tester_qa": [
        {
            "name": "Playwright & Selenium Cross-Browser Test Automation Framework",
            "tech": "Playwright, Selenium, Cypress, PyTest, TypeScript, GitHub Actions, Docker, BDD/Cucumber, Python",
            "bullets": [
                "Architected modular test automation framework with Page Object Model, BDD/Cucumber scenarios, data-driven tests, and parallel execution across Chrome, Firefox, and Safari using Playwright, Selenium WebDriver, and Cypress.",
                "Integrated into CI/CD pipeline via GitHub Actions with Docker containers; implemented smart test selection based on code changes, reducing regression test suite runtime by 60%.",
            ],
        },
        {
            "name": "API Contract Testing & Quality Platform",
            "tech": "PyTest, REST Assured, Postman, Pact, Docker, PostgreSQL, Swagger/OpenAPI, Appium, Python",
            "bullets": [
                "Built consumer-driven contract testing system validating 50+ REST API endpoints across 15 microservices with Pact broker, REST Assured assertions, Appium mobile testing, and Swagger/OpenAPI schema validation.",
                "Automated API regression testing in CI/CD pipeline; caught 30+ breaking changes per quarter before deployment, preventing production integration failures and reducing QA cycle time by 40%.",
            ],
        },
        {
            "name": "Performance Testing & AI-Assisted Quality Suite",
            "tech": "k6, JMeter, Locust, Python, Grafana, Prometheus, InfluxDB, Docker, Gatling",
            "bullets": [
                "Designed automated performance testing framework with k6, JMeter, and Locust simulating 10K+ concurrent users with realistic traffic patterns, SLA threshold monitoring, and AI-assisted test generation.",
                "Generated performance benchmarking reports with Prometheus metrics and Grafana dashboards; automated alerting on p95/p99 latency breaches reduced performance-related incidents by 50%.",
            ],
        },
    ],
    "react_native_developer": [
        {
            "name": "Cross-Platform Food Delivery App (iOS & Android)",
            "tech": "React Native, Expo SDK 52, TypeScript, Zustand, Firebase, Stripe, TanStack Query, Reanimated 3",
            "bullets": [
                "Developed cross-platform food delivery app for iOS and Android with real-time order tracking, push notifications, Stripe payment integration, and Firebase authentication using React Native with Expo SDK 52 and TypeScript.",
                "Implemented Zustand state management, TanStack Query data fetching, React Navigation deep linking, Reanimated 3 gesture animations, and offline-first architecture with MMKV storage; published with 4.6+ rating.",
            ],
        },
        {
            "name": "Social Fitness Tracker with New Architecture",
            "tech": "React Native CLI, TypeScript, New Architecture (Fabric/TurboModules/JSI), Zustand, Reanimated 3, Detox",
            "bullets": [
                "Built cross-platform fitness tracking app with React Native New Architecture (Fabric, TurboModules, JSI) for native HealthKit/Google Fit integration, achieving 2x rendering performance improvement.",
                "Implemented offline-first sync with MMKV storage, Reanimated 3 gesture animations, Detox E2E testing, and optimistic UI updates; Zustand state management with TanStack Query for efficient API caching.",
            ],
        },
        {
            "name": "Enterprise Field Service Mobile App",
            "tech": "React Native, TypeScript, Detox, EAS Build, CodePush, SQLite, Fastlane, CI/CD, Appium",
            "bullets": [
                "Developed offline-capable enterprise mobile app with job scheduling, photo capture, digital signatures, and GPS tracking using React Native CLI with SQLite for local-first data persistence.",
                "Automated CI/CD pipeline with EAS Build for cloud builds, Fastlane for App Store/Play Store deployments, CodePush for OTA updates, and Detox/Appium E2E testing with 85%+ code coverage.",
            ],
        },
    ],
    "frontend_developer": [
        {
            "name": "Real-Time Collaboration Dashboard",
            "tech": "React 19, Next.js 15 App Router, TypeScript, WebSocket, Tailwind CSS, Zustand, TanStack Query, Radix UI",
            "bullets": [
                "Built real-time collaborative workspace with drag-and-drop task boards, inline editing, and live cursor presence using React Server Components, Zustand state management, TanStack Query, and WebSocket connections.",
                "Implemented Next.js 15 App Router with SSR/SSG for SEO optimization, TypeScript strict mode, Radix UI accessible primitives, and Tailwind CSS responsive design; achieved 95+ Lighthouse score and WCAG 2.1 AA compliance.",
            ],
        },
        {
            "name": "E-Commerce Storefront with Core Web Vitals Optimization",
            "tech": "React 19, TypeScript, Vite, Tailwind CSS, Zustand, Stripe, Playwright, Vitest, REST API, Storybook",
            "bullets": [
                "Developed responsive e-commerce frontend with product catalog, faceted search, shopping cart, and Stripe checkout using React with Zustand state management, built with Vite for instant HMR and optimized bundle size.",
                "Implemented lazy loading, code splitting, image optimization, and Core Web Vitals tuning achieving 95+ Lighthouse performance score; Playwright E2E tests and Vitest unit tests reduced LCP by 40% and improved conversion rate by 12%.",
            ],
        },
        {
            "name": "Accessible Design System & Component Library",
            "tech": "React 19, Storybook, TypeScript, Tailwind CSS, Radix UI, Vitest, Playwright, WCAG 2.1",
            "bullets": [
                "Architected shared component library with 50+ accessible React components using TypeScript, Tailwind CSS, Radix UI primitives, and ARIA attributes; adopted across 4 product teams reducing UI development time by 35%.",
                "Built full Storybook documentation with Vitest unit tests, Playwright integration tests, visual regression testing, and automated WCAG 2.1 accessibility audits; published to npm with semantic versioning.",
            ],
        },
    ],
    "seo_digital_marketing": [
        {
            "name": "AI-Powered Technical SEO Audit & Analytics Platform",
            "tech": "Python, GA4, Google Search Console API, SEMrush API, React, Google Tag Manager",
            "bullets": [
                "Developed AI-powered technical SEO audit tool that crawls websites, identifies on-page/off-page issues, schema markup errors, and Core Web Vitals problems with prioritized fix recommendations.",
                "Built analytics dashboard integrating GA4, Google Search Console, and SEMrush API data with Google Tag Manager event tracking; improved organic search traffic by 45% across 10+ client websites.",
            ],
        },
        {
            "name": "Content Marketing & Email Automation Pipeline",
            "tech": "Python, WordPress API, HubSpot, Mailchimp API, A/B Testing, UTM Tracking, AI Tools",
            "bullets": [
                "Built AI-assisted content marketing pipeline with keyword research automation, SEO-optimized content generation, and multi-channel publishing across WordPress, email (Mailchimp/HubSpot), and social platforms.",
                "Implemented email marketing automation with A/B testing, UTM tracking, conversion rate optimization, and engagement analytics; increased email open rates by 28% and click-through rates by 35%.",
            ],
        },
        {
            "name": "Multi-Platform Social Media & Programmatic Ads Tool",
            "tech": "Python, React, Meta Ads API, Google Ads API, PostgreSQL, Looker, GA4, Programmatic",
            "bullets": [
                "Developed multi-platform social media scheduler with Google Ads and Meta Ads campaign management, programmatic advertising integration, and real-time engagement tracking across 10+ accounts.",
                "Built Looker analytics dashboard with GA4 integration, cross-channel PPC/SEM performance metrics, retargeting audience insights, and automated ROI reporting; reduced cost-per-acquisition by 22% through data-driven optimization.",
            ],
        },
    ],
    "data_analytics": [
        {
            "name": "Executive BI Dashboard & KPI Tracking Platform",
            "tech": "Tableau, Power BI, SQL, Snowflake, Python, Pandas, DAX, ETL, Data Modeling",
            "bullets": [
                "Designed and deployed executive-level Tableau and Power BI dashboards tracking 50+ KPIs across sales, marketing, finance, and operations with automated data refresh from Snowflake warehouse.",
                "Built star schema data models and dbt transformation layer enabling self-service analytics for 30+ business users; reduced ad-hoc reporting requests by 60% and report generation time by 70%.",
            ],
        },
        {
            "name": "A/B Testing & Experimentation Analytics Platform",
            "tech": "Python, SciPy, Statsmodels, Pandas, SQL, Snowflake, Tableau, Bayesian Analysis, Hypothesis Testing",
            "bullets": [
                "Built end-to-end A/B testing framework with Python (SciPy, Statsmodels) for statistical significance testing, power analysis, and Bayesian inference; validated 20+ product experiments per quarter.",
                "Automated experiment tracking dashboards in Tableau with SQL-powered metrics pipelines; improved product conversion rate by 15% and reduced experiment analysis time from 2 days to 2 hours.",
            ],
        },
        {
            "name": "Automated Reporting & ETL Pipeline Suite",
            "tech": "Python, Pandas, Airflow, dbt, SQL, PostgreSQL, Snowflake, Excel, openpyxl, Cron Jobs",
            "bullets": [
                "Automated 30+ manual Excel reporting workflows with Python (Pandas, openpyxl) and Apache Airflow orchestration, pulling data from PostgreSQL and Snowflake; saved 40+ analyst hours per week.",
                "Implemented dbt transformation models with data quality checks (Great Expectations), automated scheduling via Airflow DAGs, and Slack alerting for pipeline failures; achieved 99.5% data freshness SLA.",
            ],
        },
        {
            "name": "Predictive Customer Analytics & Segmentation Engine",
            "tech": "Scikit-learn, XGBoost, Python, Pandas, SQL, BigQuery, Looker, K-Means, RFM Analysis",
            "bullets": [
                "Developed customer churn prediction model with Scikit-learn (XGBoost, Logistic Regression) and feature engineering on 50+ behavioral variables; proactive retention campaigns reduced churn by 12%.",
                "Built RFM segmentation and K-Means clustering pipeline in Python analyzing 100K+ customer transactions; Looker dashboards enabled targeted marketing improving cross-sell conversion by 20%.",
            ],
        },
    ],
}



# ============================================================================
# ORM -> dict converter
# ============================================================================

def _role_to_dict(role) -> dict:
    """Convert a Role ORM object (with loaded relationships) to a template dict."""
    skills = {s.category: (s.skills or []) for s in role.skills}
    clients = []
    for e in role.experiences:
        clients.append({
            "client_name": getattr(e, "client_name", "") or "",
            "client_location": getattr(e, "client_location", "") or "",
            "min_years": getattr(e, "min_years", 1) or 1,
            "position_index": e.position_index,
            "bullets": e.bullets or [],
        })
    clients.sort(key=lambda c: c["position_index"])
    return {
        "key": role.key,
        "title": role.title,
        "previous_title": role.previous_title or "",
        "summary": role.summary or "",
        "skills": skills,
        "clients": clients,
        "focus": [f.area for f in role.focus_areas],
        "achievements": [a.text for a in role.achievements],
        "coursework": role.coursework or "",
    }


# ============================================================================
# Public API helpers
# ============================================================================

def list_templates(db):
    """Return a summary list of all roles (key, title, summary, skills, focus).

    Reads from the Neon database.  *db* is required.
    """
    from neon_models import Role
    roles = db.query(Role).filter(Role.is_active == True).order_by(Role.sort_order).all()
    results = []
    for r in roles:
        d = _role_to_dict(r)
        results.append({
            "key": d["key"],
            "title": d["title"],
            "summary": d["summary"],
            "skills": [s for vals in d["skills"].values() for s in vals],
            "focus": d["focus"],
        })
    return results


def get_template(key: str, db):
    """Return the full template dict for a role key, or None.

    Reads from the Neon database.  *db* is required.
    """
    from neon_models import Role
    role = db.query(Role).filter(Role.key == key, Role.is_active == True).first()
    if role:
        return _role_to_dict(role)
    return None


# ============================================================================
# PDF Resume Generator (ATS-friendly, single page)
# ============================================================================

def _sanitize(text: str) -> str:
    replacements = {
        "‑": "-",
        "—": "--",
        "–": "-",
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "…": "...",
        "•": "-",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode("latin-1", errors="replace").decode("latin-1")

class _ResumePDF(FPDF):
    """Custom FPDF subclass for clean, ATS-optimized resume layout."""

    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_margins(left=12, top=8, right=12)
        self.set_auto_page_break(auto=True, margin=8)

    def cell(self, *args, text="", **kwargs):
        """Override cell() to sanitize Unicode before rendering."""
        return super().cell(*args, text=_sanitize(str(text)), **kwargs)

    def multi_cell(self, *args, text="", **kwargs):
        """Override multi_cell() to sanitize Unicode before rendering."""
        return super().multi_cell(*args, text=_sanitize(str(text)), **kwargs)

    def section_header(self, title: str):
        """Draw a bold section title with a thin horizontal rule below."""
        self.set_font("Helvetica", "B", 10.5)
        self.set_text_color(30, 30, 30)
        self.cell(w=0, h=6, text=title.upper(), new_x="LMARGIN", new_y="NEXT")
        y = self.get_y()
        self.set_draw_color(80, 80, 80)
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.ln(1.5)

    def bullet(self, text: str, indent: float = 4):
        """Render a bullet point with hanging indent."""
        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(50, 50, 50)
        x = self.get_x() + indent
        bullet_w = self.w - self.r_margin - x
        self.set_x(x)
        self.cell(w=4, h=4, text="-")
        self.multi_cell(w=bullet_w - 4, h=4, text=text)
        self.ln(0.3)


def _generate_experience_bullets(template: dict) -> list:
    """Generate generic professional responsibility bullets from skill categories."""
    skills = template.get("skills", {})
    bullets = []
    for cat, vals in skills.items():
        if not vals:
            continue
        top = ", ".join(vals[:4])
        cl = cat.lower()
        if "programming" in cl or "language" in cl:
            bullets.append(
                f"Develop and maintain Python-based backend applications and REST APIs using {top}."
            )
        elif "backend" in cl:
            bullets.append(
                f"Design backend services, application logic, and API integrations to support "
                f"scalable web applications and reliable data exchange between systems."
            )
        elif "database" in cl:
            bullets.append(
                f"Work with {top} for data persistence, querying, caching, and application performance."
            )
        elif "aws" in cl or "cloud" in cl:
            bullets.append(
                f"Integrate cloud services including {top} to support cloud-based workflows "
                f"and asynchronous processing."
            )
        elif "data" in cl and "base" not in cl:
            bullets.append(
                f"Build and maintain data-processing workflows using {top}."
            )
        elif "async" in cl:
            bullets.append(
                f"Implement background jobs and event-driven workflows using {top}."
            )
        elif "devops" in cl or "ci" in cl:
            bullets.append(
                f"Support Docker-based development environments, CI/CD workflows, testing, "
                f"debugging, production issue resolution, and ongoing application maintenance."
            )
        elif "frontend" in cl:
            bullets.append(
                f"Collaborate on frontend integration using {top} and troubleshoot issues "
                f"across application and API layers."
            )
        elif "testing" in cl or "test" in cl or "qa" in cl:
            bullets.append(
                f"Write and maintain automated tests using {top}."
            )
        elif "genai" in cl or "ai" in cl or "ml" in cl:
            bullets.append(
                f"Develop proof-of-concept solutions involving {top}."
            )
        elif "tool" in cl:
            pass
        else:
            bullets.append(f"Work with {top} for {cat.lower()} tasks.")
    return bullets


def generate_pdf_resume(role_key: str, profile: dict, db, experience_years: int = 4, template: dict = None) -> bytes:
    """
    Generate an ATS-friendly PDF resume matching the Professional Experience +
    Project Experience layout.
    """
    if not template:
        template = get_template(role_key, db=db)
    if not template:
        raise ValueError(f"Unknown role key: {role_key}")

    exp_years = max(1, min(10, experience_years))

    name = (profile.get("name") or "YOUR NAME").upper()
    title = template["title"]
    email = profile.get("email") or "email@example.com"
    phone = profile.get("phone") or "+91 00000 00000"
    location = profile.get("location") or "City, India"
    education = profile.get("education") or "B.Tech / B.Sc, Your College"
    from datetime import date
    grad_year = str(date.today().year - exp_years)

    c1_name = profile.get("company_1_name") or "CubexO Software Solutions"

    all_clients = template.get("clients", [])
    visible = [c for c in all_clients if c["min_years"] <= exp_years]
    visible.sort(key=lambda c: c["position_index"])
    dates = _compute_client_dates(visible, exp_years)

    summary = (template["summary"]
               .replace("{experience_years}", str(exp_years))
               .replace("4+", str(exp_years)))

    pdf = _ResumePDF()
    pdf.add_page()

    # ── Header: Name + Title ──────────────────────────────────────────
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(20, 20, 20)
    pdf.cell(w=0, h=9, text=name, align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(50, 50, 50)
    pdf.cell(w=0, h=5, text=title, align="C", new_x="LMARGIN", new_y="NEXT")

    contact_parts = [p for p in [location, phone, email] if p]
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(
        w=0, h=4.5,
        text="  |  ".join(contact_parts),
        align="C", new_x="LMARGIN", new_y="NEXT",
    )
    pdf.ln(2)

    # ── Professional Summary ──────────────────────────────────────────
    pdf.section_header("Professional Summary")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(50, 50, 50)
    pdf.multi_cell(w=0, h=4, text=summary)
    pdf.ln(1.5)

    # ── Education ─────────────────────────────────────────────────────
    pdf.section_header("Education")
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(w=0, h=5, text=education)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(w=0, h=5, text=grad_year,
             align="R", new_x="LMARGIN", new_y="NEXT")
    coursework = template.get("coursework", "")
    if coursework:
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_text_color(40, 40, 40)
        pdf.cell(w=28, h=4.5, text="Coursework:")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(60, 60, 60)
        save_margin = pdf.l_margin
        pdf.l_margin = pdf.get_x()
        pdf.multi_cell(w=0, h=4.5, text=coursework)
        pdf.l_margin = save_margin
    pdf.ln(1)

    # ── Technical Skills ──────────────────────────────────────────────
    pdf.section_header("Technical Skills")
    cat_names = list(template["skills"].keys())
    pdf.set_font("Helvetica", "B", 8.5)
    cat_w = max(pdf.get_string_width(c + ":") for c in cat_names) + 3 if cat_names else 38
    for category, skill_list in template["skills"].items():
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_text_color(40, 40, 40)
        pdf.cell(w=cat_w, h=4.5, text=f"{category}:")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(60, 60, 60)
        skills_text = ", ".join(skill_list)
        save_margin = pdf.l_margin
        pdf.l_margin = pdf.get_x()
        pdf.multi_cell(w=0, h=4.5, text=skills_text)
        pdf.l_margin = save_margin
        pdf.ln(0.2)
    pdf.ln(1)

    # ── Professional Experience ───────────────────────────────────────
    pdf.section_header("Professional Experience")

    cubexo_dur = dates[-1]["start"] + " -- Present" if dates else "Present"

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(w=0, h=5, text=c1_name)
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(w=0, h=5, text=cubexo_dur,
             align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.set_text_color(60, 60, 60)
    pdf.cell(w=0, h=4.5, text=title,
             new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)

    for b in _generate_experience_bullets(template):
        pdf.bullet(b)
    pdf.ln(1)

    # ── Project Experience ────────────────────────────────────────────
    if visible:
        pdf.section_header("Project Experience")
        for i, client in enumerate(visible):
            dur = dates[i]["dur"] if i < len(dates) else ""
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(30, 30, 30)
            pdf.cell(w=0, h=5, text=client["client_name"])
            pdf.set_font("Helvetica", "I", 8)
            pdf.set_text_color(100, 100, 100)
            pdf.cell(w=0, h=5, text=dur,
                     align="R", new_x="LMARGIN", new_y="NEXT")
            for b in client.get("bullets", []):
                pdf.bullet(b)
            pdf.ln(0.5)
        pdf.ln(0.5)

    # ── Key Achievements ─────────────────────────────────────────────
    achievements = template.get("achievements", [])
    if achievements:
        pdf.section_header("Key Achievements")
        for a in achievements:
            pdf.bullet(a)
        pdf.ln(1)

    return bytes(pdf.output())


def generate_pdf_resume_from_data(ai_result: dict, profile: dict) -> bytes:
    """Generate PDF from AI-tailored resume data."""
    name = (profile.get("name") or "YOUR NAME").upper()
    title = ai_result.get("matched_title", "Software Developer")
    email = profile.get("email") or "email@example.com"
    phone = profile.get("phone") or "+91 00000 00000"
    location = profile.get("location") or "City, India"
    education = profile.get("education") or "B.Tech / B.Sc, Your College"
    from datetime import date
    exp_years = ai_result.get("experience_years", 4)
    if isinstance(exp_years, str):
        exp_years = int("".join(c for c in exp_years if c.isdigit()) or "4")
    grad_year = str(date.today().year - exp_years)

    pdf = _ResumePDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(20, 20, 20)
    pdf.cell(w=0, h=9, text=name, align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(50, 50, 50)
    pdf.cell(w=0, h=5, text=title, align="C", new_x="LMARGIN", new_y="NEXT")

    contact_parts = [p for p in [location, phone, email] if p]
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(w=0, h=4.5, text="  |  ".join(contact_parts),
             align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    summary = ai_result.get("summary", "")
    if summary:
        pdf.section_header("Professional Summary")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(50, 50, 50)
        pdf.multi_cell(w=0, h=4, text=summary)
        pdf.ln(1.5)

    # ── Education ─────────────────────────────────────────────────────
    pdf.section_header("Education")
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(w=0, h=5, text=education)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(w=0, h=5, text=grad_year,
             align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)

    skills = ai_result.get("skills", [])
    if skills:
        pdf.section_header("Technical Skills")
        cat_names = [c.get("category", "") for c in skills if isinstance(c, dict) and c.get("category")]
        pdf.set_font("Helvetica", "B", 8.5)
        cat_w = max(pdf.get_string_width(c + ":") for c in cat_names) + 3 if cat_names else 38
        for cat_obj in skills:
            if isinstance(cat_obj, str):
                continue
            cat = cat_obj.get("category", "")
            items = cat_obj.get("skills", [])
            if not cat or not items:
                continue
            pdf.set_font("Helvetica", "B", 8.5)
            pdf.set_text_color(40, 40, 40)
            pdf.cell(w=cat_w, h=4.5, text=f"{cat}:")
            pdf.set_font("Helvetica", "", 8.5)
            pdf.set_text_color(60, 60, 60)
            save_margin = pdf.l_margin
            pdf.l_margin = pdf.get_x()
            pdf.multi_cell(w=0, h=4.5, text=", ".join(items))
            pdf.l_margin = save_margin
            pdf.ln(0.2)
        pdf.ln(1)

    experience = ai_result.get("experience", [])
    if experience:
        pdf.section_header("Professional Experience")
        for exp in experience:
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(30, 30, 30)
            company = exp.get("company", "")
            loc = exp.get("location", "")
            pdf.cell(w=0, h=5, text=company)
            if loc:
                pdf.set_font("Helvetica", "I", 8)
                pdf.set_text_color(100, 100, 100)
                pdf.cell(w=0, h=5, text=loc,
                         align="R", new_x="LMARGIN", new_y="NEXT")
            else:
                pdf.ln(5)
            for b in exp.get("bullets", []):
                pdf.bullet(b)
            pdf.ln(0.5)
        pdf.ln(0.5)

    projects = ai_result.get("projects", [])
    if projects:
        pdf.section_header("Projects")
        for p in projects:
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(30, 30, 30)
            pdf.cell(w=0, h=5, text=p.get("name", ""))
            pdf.set_font("Helvetica", "I", 8)
            pdf.set_text_color(100, 100, 100)
            pdf.cell(w=0, h=5, text=p.get("tech", ""),
                     align="R", new_x="LMARGIN", new_y="NEXT")
            for b in p.get("bullets", []):
                pdf.bullet(b)
            pdf.ln(0.5)
        pdf.ln(0.5)

    achievements = ai_result.get("achievements", [])
    if achievements:
        pdf.section_header("Key Achievements")
        for a in achievements:
            pdf.bullet(a)
        pdf.ln(1)

    return bytes(pdf.output())


# ============================================================================
# LaTeX Resume Generator (ATS-friendly format)
# ============================================================================

def _latex_escape(value: str) -> str:
    """Escape special LaTeX characters in a string."""
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&", "%": r"\%", "$": r"\$",
        "#": r"\#", "_": r"\_", "{": r"\{",
        "}": r"\}", "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(c, c) for c in str(value))


def _normalize_link(value: str, fallback: str) -> str:
    """Strip protocol prefix from a URL for display."""
    value = (value or fallback).strip()
    return value.replace("https://", "").replace("http://", "").rstrip("/")


def _tex_resume_items(items):
    """Render bullets using \\resumeItem macro."""
    return "\n".join(
        f"          \\resumeItem{{{_latex_escape(item)}}}"
        for item in items
    )


def _tex_skill_items(skills):
    """Render skill categories using \\resumeItem macro."""
    return "\n".join(
        f"  \\resumeItem{{\\textbf{{{_latex_escape(cat)}}}: {_latex_escape(', '.join(vals))}}}"
        for cat, vals in skills.items()
    )


def _tex_projects_section(role_key: str) -> str:
    """Render a LaTeX Projects section if the role has projects."""
    projects = ROLE_PROJECTS.get(role_key, [])
    if not projects:
        return ""
    blocks = []
    for proj in projects:
        bullets = "\n".join(
            f"          \\resumeItem{{{_latex_escape(b)}}}"
            for b in proj["bullets"]
        )
        block = (
            "  \\resumeSubheading\n"
            "      {" + _latex_escape(proj["name"]) + "}{}\n"
            "      {" + _latex_escape(proj["tech"]) + "}{}\n"
            "      \\resumeItemListStart\n"
            + bullets + "\n"
            "      \\resumeItemListEnd"
        )
        blocks.append(block)
    return (
        "\\section{Projects}\n"
        "\\resumeSubHeadingList\n"
        + "\n".join(blocks) + "\n"
        "\\resumeSubHeadingListEnd"
    )


def _compute_client_dates(clients, experience_years):
    """Compute realistic date ranges for each client working backwards from now."""
    from datetime import date, timedelta
    today = date.today()
    start = today - timedelta(days=experience_years * 365)
    total_months = experience_years * 12
    n = len(clients)
    if n == 0:
        return []

    months_per = max(total_months // n, 6)
    results = []
    cursor = start
    for i, c in enumerate(reversed(clients)):
        is_latest = (i == n - 1)
        if is_latest:
            end_str = "Present"
        else:
            end_date = cursor + timedelta(days=months_per * 30)
            end_str = end_date.strftime("%b %Y")
        start_str = cursor.strftime("%b %Y")
        results.append({"start": start_str, "end": end_str, "dur": f"{start_str} -- {end_str}"})
        cursor = cursor + timedelta(days=months_per * 30 + 15)
    results.reverse()
    return results


def make_latex_resume(template: dict, basics: dict, experience_years: int = 4) -> str:
    """Generate an ATS-friendly LaTeX resume with Professional Experience +
    Project Experience layout matching Mohit's pattern."""
    name = (basics.get("name") or "YOUR NAME").upper()
    email = basics.get("email") or "email@example.com"
    phone = basics.get("phone") or "+91 00000 00000"
    location = basics.get("location") or "India"
    linkedin = _normalize_link(basics.get("linkedin"), "linkedin.com/in/profile")
    github = _normalize_link(basics.get("github"), "github.com/username")
    portfolio = _normalize_link(basics.get("portfolio"), "yourportfolio.com")

    edu_text = basics.get("education") or "B.Tech in Computer Science & Engineering"
    edu_parts = edu_text.split(",", 1)
    edu_degree = edu_parts[0].strip()
    edu_institution = edu_parts[1].strip() if len(edu_parts) > 1 else "University"
    grad_year = basics.get("graduation_year") or "2022 -- 2026"

    title = template["title"]
    exp_years = max(1, min(10, experience_years))

    summary = (_latex_escape(template["summary"])
               .replace("{experience_years}", str(exp_years))
               .replace(_latex_escape("4+"), str(exp_years))
               .replace("4+", str(exp_years)))

    c1_name = basics.get("company_1_name") or "CubexO Software Solutions"
    c1_loc = basics.get("company_1_location") or "Indore, India"
    c1_role = basics.get("company_1_role") or title

    all_clients = template.get("clients", [])
    visible = [c for c in all_clients if c["min_years"] <= exp_years]
    visible.sort(key=lambda c: c["position_index"])

    dates = _compute_client_dates(visible, exp_years)
    if dates:
        cubexo_dur = dates[-1]["start"] + " -- Present"
    else:
        cubexo_dur = basics.get("company_1_duration") or "Dec 2025 -- Present"

    # General experience bullets
    gen_bullets = _generate_experience_bullets(template)
    gen_bullets_tex = "\n".join(
        f"          \\resumeItem{{{_latex_escape(b)}}}"
        for b in gen_bullets
    )

    exp_section = (
        "  \\resumeSubheading\n"
        "      {" + _latex_escape(c1_name) + "}{" + _latex_escape(cubexo_dur) + "}\n"
        "      {" + _latex_escape(c1_role) + "}{" + _latex_escape(c1_loc) + "}\n"
        "      \\resumeItemListStart\n"
        + gen_bullets_tex + "\n"
        "      \\resumeItemListEnd"
    )

    # Project Experience blocks (from client entries)
    project_blocks = []
    for i, client in enumerate(visible):
        dur = dates[i]["dur"] if i < len(dates) else ""
        bullets_tex = "\n".join(
            f"          \\resumeItem{{{_latex_escape(b)}}}"
            for b in client.get("bullets", [])
        )
        block = (
            "  \\resumeSubheading\n"
            "      {" + _latex_escape(client["client_name"]) + "}{" + _latex_escape(dur) + "}\n"
            "      {}{}\n"
            "      \\resumeItemListStart\n"
            + bullets_tex + "\n"
            "      \\resumeItemListEnd"
        )
        project_blocks.append(block)

    project_section = ""
    if project_blocks:
        project_section = (
            "\\section{Project Experience}\n"
            "\\resumeSubHeadingList\n"
            + "\n".join(project_blocks) + "\n"
            "\\resumeSubHeadingListEnd"
        )

    skills_section = _tex_skill_items(template.get("skills", {}))

    esc_name = _latex_escape(name)
    esc_title = _latex_escape(title)
    esc_email = _latex_escape(email)
    esc_phone = _latex_escape(phone)
    esc_location = _latex_escape(location)
    esc_linkedin_display = _latex_escape(linkedin)
    esc_github_display = _latex_escape(github)
    esc_portfolio_display = _latex_escape(portfolio)
    esc_edu_degree = _latex_escape(edu_degree)
    esc_edu_institution = _latex_escape(edu_institution)
    esc_grad_year = _latex_escape(grad_year)

    return f"""\\documentclass[letterpaper,11pt]{{article}}

\\usepackage{{latexsym}}
\\usepackage[T1]{{fontenc}}
\\usepackage[left=0.8in, right=0.8in, top=0.8in, bottom=0.8in]{{geometry}}
\\usepackage{{titlesec}}
\\usepackage{{marvosym}}
\\usepackage[usenames,dvipsnames]{{color}}
\\usepackage{{verbatim}}
\\usepackage{{enumitem}}
\\usepackage[hidelinks]{{hyperref}}
\\usepackage{{fancyhdr}}
\\usepackage[english]{{babel}}
\\input{{glyphtounicode}}

\\usepackage[sfdefault]{{roboto}}

\\pagestyle{{fancy}}
\\fancyhf{{}}
\\fancyfoot{{}}
\\renewcommand{{\\headrulewidth}}{{0pt}}
\\renewcommand{{\\footrulewidth}}{{0pt}}

\\urlstyle{{same}}
\\raggedbottom
\\raggedright

\\titleformat{{\\section}}{{\\Large\\bfseries\\scshape\\raggedright}}{{}}{{0em}}{{}}[\\titlerule]
\\titlespacing*{{\\section}}{{0pt}}{{12pt}}{{8pt}}

\\pdfgentounicode=1

\\newcommand{{\\resumeItem}}[1]{{\\item\\small{{#1}}}}

\\newcommand{{\\resumeSubheading}}[4]{{
  \\item
    \\textbf{{#1}} \\hfill #2 \\\\
    \\textit{{#3}} \\hfill \\textit{{#4}} \\vspace{{4pt}}
}}

\\newcommand{{\\resumeSubHeadingList}}{{\\begin{{itemize}}[leftmargin=0in, label={{}}]}}
\\newcommand{{\\resumeSubHeadingListEnd}}{{\\end{{itemize}}}}

\\newcommand{{\\resumeItemListStart}}{{\\begin{{itemize}}[leftmargin=0.2in, itemsep=4pt]}}
\\newcommand{{\\resumeItemListEnd}}{{\\end{{itemize}}\\vspace{{4pt}}}}

\\begin{{document}}

\\begin{{center}}
  \\textbf{{\\Huge {esc_name}}} \\\\ \\vspace{{4pt}}
  {esc_title} \\\\ \\vspace{{4pt}}
  \\small {esc_location} \\textbar{{}} {esc_phone} \\textbar{{}} \\href{{mailto:{esc_email}}}{{{esc_email}}}
\\end{{center}}

\\section*{{Professional Summary}}
\\vspace{{4pt}}
{summary}

\\section{{Technical Skills}}
\\resumeSubHeadingList
{skills_section}
\\resumeSubHeadingListEnd

\\section{{Professional Experience}}
\\resumeSubHeadingList
{exp_section}
\\resumeSubHeadingListEnd

{project_section}

\\section{{Education}}
\\resumeSubHeadingList
  \\resumeSubheading
      {{{esc_edu_degree}}}{{{esc_grad_year}}}
      {{{esc_edu_institution}}}{{}}
\\resumeSubHeadingListEnd

\\end{{document}}"""
