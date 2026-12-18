"""Demo data: two accounts and a dozen jobs.  Run with:  python -m app.seed

All companies and people here are invented.
"""

from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import Job, User
from .security import hash_password

DEMO_PASSWORD = "demo1234"

JOBS = [
    ("Backend Engineer (Python)", "Nimbus Freight Labs", "Bengaluru", "full-time", "hybrid", 1, "₹12-18 LPA",
     ["Python", "FastAPI", "PostgreSQL", "Docker", "AWS"],
     "Build and run the APIs that price and track 40,000 truck shipments a day. You will own services end to "
     "end: design, tests, deployment and on-call. We care more about clear thinking and working software than "
     "about the framework you used last."),
    ("Frontend Developer (React)", "Tulsi Health Systems", "Pune", "full-time", "onsite", 0, "₹6-10 LPA",
     ["React", "JavaScript", "TypeScript", "CSS", "REST APIs"],
     "Turn clinic workflows into fast, accessible screens used by nurses on low-end Android tablets. You will "
     "work with one designer and two backend engineers, and ship to real clinics every two weeks."),
    ("SDE Intern", "Kagaz Payments", "Remote", "internship", "remote", 0, "₹40,000 per month",
     ["Java", "Data Structures", "SQL", "Git"],
     "Six-month internship on the settlements team. You will fix real bugs in the first week, write a design "
     "note for one feature, and present it to the team. Strong fundamentals matter more than prior internships."),
    ("Data Analyst", "Monsoon Retail Co", "Gurugram", "full-time", "hybrid", 1, "₹7-11 LPA",
     ["SQL", "Python", "Excel", "Power BI", "Statistics"],
     "Answer pricing and inventory questions for 120 stores. Expect messy data, weekly dashboards, and "
     "category managers who want a recommendation rather than a chart."),
    ("Machine Learning Engineer", "Sitar AI", "Bengaluru", "full-time", "hybrid", 2, "₹18-28 LPA",
     ["Python", "PyTorch", "LangChain", "LLMs", "Docker"],
     "Ship LLM features for customer-support teams: retrieval, tool-calling agents and the evaluation harness "
     "that tells us whether a change helped. You should be comfortable reading papers and deleting your own code."),
    ("Full Stack Developer (MERN)", "Dhaba Commerce", "Hyderabad", "full-time", "onsite", 1, "₹8-14 LPA",
     ["Node.js", "React", "MongoDB", "Express", "JavaScript"],
     "Build the ordering and billing product used by 3,000 small restaurants. You will work across the stack, "
     "from MongoDB schemas to the React billing screen, and talk to restaurant owners every month."),
    ("DevOps Engineer", "Patang Cloud", "Remote", "full-time", "remote", 3, "₹20-30 LPA",
     ["AWS", "Kubernetes", "Terraform", "CI/CD", "Linux"],
     "Run a multi-tenant Kubernetes platform on AWS. Your work: Terraform modules, deployment pipelines, cost "
     "reviews and a calm incident process. On-call is shared by five engineers."),
    ("Android Developer", "Rasta Mobility", "Mumbai", "full-time", "hybrid", 1, "₹9-15 LPA",
     ["Kotlin", "Android", "Jetpack Compose", "REST APIs"],
     "Own features in the driver app used on 60,000 phones, many with poor networks. Offline-first sync, "
     "battery use and crash-free sessions are the numbers you will be measured on."),
    ("QA Automation Engineer", "Kamal Insurtech", "Chennai", "contract", "onsite", 2, "₹90,000 per month",
     ["Selenium", "Python", "API Testing", "Jenkins"],
     "Twelve-month contract to build an API and UI regression suite for a claims platform. You will replace a "
     "400-case manual checklist with tests that run on every merge."),
    ("Product Analyst Intern", "Aam Learn", "Remote", "internship", "remote", 0, "₹25,000 per month",
     ["SQL", "Excel", "Product Analytics", "Communication"],
     "Help the product team understand why learners drop off in week two. You will write SQL, run one "
     "experiment end to end, and present what you found to the founders."),
    ("Backend Developer (NestJS)", "Mor Ads", "Noida", "full-time", "hybrid", 1, "₹10-16 LPA",
     ["Node.js", "NestJS", "TypeScript", "PostgreSQL", "Redis"],
     "Build campaign and billing services for an ad platform that handles bursts of 5,000 requests a second. "
     "Typed APIs, queues and careful database migrations are most of the job."),
    ("Junior Data Engineer", "Bargad Logistics", "Pune", "full-time", "hybrid", 0, "₹6-9 LPA",
     ["Python", "SQL", "Airflow", "Spark"],
     "Maintain the pipelines that move warehouse scans into the analytics warehouse every 15 minutes. A good "
     "first data job: clear ownership, code review on every change, and a senior engineer to learn from."),
]


def seed() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == "recruiter@demo.dev")):
            print("Demo data already exists - nothing to do.")
            return

        recruiter = User(
            name="Meera Iyer", email="recruiter@demo.dev", role="recruiter",
            password_hash=hash_password(DEMO_PASSWORD),
        )
        candidate = User(
            name="Arjun Verma", email="candidate@demo.dev", role="candidate",
            password_hash=hash_password(DEMO_PASSWORD),
        )
        db.add_all([recruiter, candidate])
        db.flush()

        for title, company, location, job_type, work_mode, experience, salary, skills, description in JOBS:
            db.add(Job(
                recruiter_id=recruiter.id, title=title, company=company, location=location,
                job_type=job_type, work_mode=work_mode, experience_min=experience, salary=salary,
                skills=skills, description=description,
            ))
        db.commit()

    print(f"Added {len(JOBS)} jobs and two demo accounts (password: {DEMO_PASSWORD}):")
    print("  recruiter@demo.dev   candidate@demo.dev")


if __name__ == "__main__":
    seed()
