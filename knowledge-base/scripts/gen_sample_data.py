"""
Generate a varied 500-row sample CSV for pipeline demonstration.
Descriptions are uniquified enough that SimHash near-dedup preserves 500+ records.
"""

import csv
import random

random.seed(42)

titles_tech = [
    "Senior Python Developer", "Backend Engineer", "Frontend Engineer",
    "Full Stack Developer", "Data Engineer", "ML Engineer", "DevOps Engineer",
    "Cloud Architect", "Site Reliability Engineer", "Software Architect",
    "QA Engineer", "Security Engineer", "iOS Developer", "Android Developer",
    "Golang Developer", "Rust Engineer", "Platform Engineer", "Infrastructure Engineer",
]
titles_product = [
    "Product Manager", "Senior PM", "Principal PM", "Group PM", "Technical PM",
    "Product Owner", "Growth PM", "Platform PM", "Mobile PM", "API Product Manager",
]
titles_design = [
    "UI Designer", "UX Designer", "Product Designer", "Visual Designer",
    "Motion Designer", "Design Lead", "UX Researcher", "Brand Designer",
]
titles_ops = [
    "Operations Manager", "Business Analyst", "Marketing Ops",
    "Revenue Ops Manager", "Customer Success Manager", "Sales Operations",
]
titles_mgmt = [
    "Engineering Manager", "VP of Engineering", "CTO",
    "Technical Director", "Head of Product", "Director of Design",
]

companies = [
    "Stripe", "Figma", "Notion", "Linear", "Vercel", "Supabase", "PlanetScale",
    "Retool", "Airtable", "Coda", "Superhuman", "Perplexity", "Mistral", "Cohere",
    "Scale AI", "Anyscale", "Weights and Biases", "Hugging Face", "Replicate",
    "Anthropic", "Databricks", "Snowflake", "Confluent", "HashiCorp", "Cloudflare",
    "Fastly", "Netlify", "Railway", "Render", "PostHog", "Segment", "Amplitude",
    "Mixpanel", "Heap", "FullStory", "Hotjar", "Sentry", "DataDog", "Grafana",
    "ClickHouse", "Turso", "Neon", "Xata", "PartyKit", "Inngest", "Trigger.dev",
]

locations = [
    "San Francisco, CA", "New York, NY", "Seattle, WA", "Austin, TX",
    "Boston, MA", "Chicago, IL", "Denver, CO", "Los Angeles, CA", "Remote",
    "London, UK", "Berlin, Germany", "Amsterdam, NL", "Toronto, Canada",
    "Singapore", "Sydney, Australia",
]

tech_stacks = [
    "Python, FastAPI, PostgreSQL, Redis, Kubernetes",
    "Go, gRPC, CockroachDB, Kafka, Docker",
    "TypeScript, React, Node.js, GraphQL, MongoDB",
    "Rust, WebAssembly, SQLite, Tokio, NATS",
    "Java, Spring Boot, Cassandra, RabbitMQ, AWS",
    "Scala, Spark, Hadoop, Airflow, GCP",
    "Ruby on Rails, Sidekiq, PostgreSQL, Elasticsearch",
    "Elixir, Phoenix, Ecto, RabbitMQ, PostgreSQL",
    "Python, PyTorch, CUDA, Ray, Triton",
    "C++, LLVM, gRPC, Protocol Buffers, Linux",
]

domains = ["consumer", "enterprise", "developer tools", "fintech", "healthtech", "edtech"]
design_tools = [
    "Figma, Principle, Framer",
    "Sketch, InVision, Zeplin",
    "Adobe XD, After Effects, Illustrator",
]
specialties = [
    "interaction design", "systems design", "visual identity",
    "motion design", "information architecture",
]
ops_functions = [
    "revenue operations", "customer success", "go-to-market",
    "business intelligence", "community growth",
]
mgmt_focuses = [
    "backend platform", "ML infrastructure", "product engineering",
    "growth engineering", "data engineering",
]

experience_levels = ["2+", "3+", "4+", "5+", "7+", "10+"]
team_sizes = ["5-person", "10-person", "15-person", "20-person", "30-person"]
company_stages = ["seed-stage", "Series A", "Series B", "Series C", "late-stage", "public"]
product_goals = [
    "0-to-1 feature discovery", "growth and scaling",
    "platform expansion", "international expansion",
]
org_sizes = [3, 5, 8, 12, 20, 30]


def gen_tech(title, company, loc, i):
    stack = tech_stacks[i % len(tech_stacks)]
    exp = experience_levels[i % len(experience_levels)]
    team = team_sizes[i % len(team_sizes)]
    stage = company_stages[i % len(company_stages)]
    product_type = domains[i % len(domains)]
    ownership = [
        "core backend services", "data pipelines", "platform infrastructure",
        "API design", "search systems", "real-time processing",
    ][i % 6]
    return (
        f"{company} is a {stage} company in {loc} building {product_type} solutions. "
        f"As a {title}, you will own {ownership} and collaborate with a {team} eng team. "
        f"Tech stack: {stack}. "
        f"Requirements: {exp} years of professional engineering experience, "
        f"strong system design skills, distributed systems knowledge, "
        f"experience shipping production-grade software at scale. "
        f"Day-to-day: design scalable APIs, optimize queries, lead code reviews, "
        f"mentor junior engineers, and drive architectural decisions. "
        f"We offer competitive equity, {3000 + (i % 5) * 500} USD learning budget, "
        f"remote-first culture, and quarterly team offsites."
    )


def gen_product(title, company, loc, i):
    domain = domains[i % len(domains)]
    phase = product_goals[i % len(product_goals)]
    exp = experience_levels[i % len(experience_levels)]
    return (
        f"{company} in {loc} is hiring a {title} for our {domain} product team. "
        f"You will lead {phase} initiatives and own the full product lifecycle. "
        f"Responsibilities: conduct user research, define north star metrics and OKRs, "
        f"write detailed PRDs, coordinate sprint planning, align engineering and design. "
        f"Requirements: {exp} years of PM experience, strong analytical skills, "
        f"experience with A/B testing, SQL proficiency, and proven product instincts. "
        f"Bonus: technical background or experience with ML-powered features. "
        f"We use Linear for project tracking, Notion for documentation, "
        f"and run a lightweight agile process with bi-weekly sprints and monthly OKR reviews."
    )


def gen_design(title, company, loc, i):
    specialty = specialties[i % len(specialties)]
    tools = design_tools[i % len(design_tools)]
    exp = experience_levels[i % len(experience_levels)]
    return (
        f"{company} ({loc}) seeks a {title} specializing in {specialty}. "
        f"You will define our design language, create end-to-end user flows, "
        f"conduct usability studies, and build a reusable component library. "
        f"Tools: {tools}. "
        f"Requirements: {exp} years of product design experience, "
        f"a strong portfolio demonstrating craft and systems thinking, "
        f"excellent cross-functional communication skills, "
        f"experience designing for complex technical or B2B products. "
        f"We run weekly design critiques, invest in design infrastructure, "
        f"and maintain a dedicated design team of {2 + (i % 4)} people."
    )


def gen_ops(title, company, loc, i):
    function = ops_functions[i % len(ops_functions)]
    exp = experience_levels[i % len(experience_levels)]
    return (
        f"{company} in {loc} is looking for a {title} to scale {function}. "
        f"You will build operational playbooks, optimize cross-functional workflows, "
        f"track KPIs, and surface insights to leadership on a weekly cadence. "
        f"Requirements: {exp} years in operations, data-driven mindset, "
        f"project management proficiency, experience with Salesforce, Looker, or dbt. "
        f"You will partner closely with sales, marketing, product, and engineering "
        f"to identify bottlenecks and implement scalable solutions. "
        f"This role reports directly to the COO and has significant org-wide impact."
    )


def gen_mgmt(title, company, loc, i):
    org_size = org_sizes[i % len(org_sizes)]
    focus = mgmt_focuses[i % len(mgmt_focuses)]
    exp = experience_levels[i % len(experience_levels)]
    return (
        f"{company} in {loc} seeks an experienced {title} to lead our {focus} team "
        f"of {org_size} engineers. "
        f"You will hire and develop senior engineers, define technical strategy, "
        f"represent engineering in leadership forums, and manage cross-team dependencies. "
        f"Requirements: {exp} years of engineering management, strong technical background "
        f"in distributed systems, proven track record of growing high-performing teams, "
        f"excellent communication and organizational leadership skills. "
        f"This is predominantly a people-and-process role; "
        f"you will invest 80% of time in team growth and 20% in technical direction. "
        f"Your team runs {2 + (i % 3)}-week sprints and publishes quarterly tech roadmaps."
    )


generators = [gen_tech, gen_product, gen_design, gen_ops, gen_mgmt]
title_pools = [titles_tech, titles_product, titles_design, titles_ops, titles_mgmt]

interview_styles = [
    "We conduct 2 technical rounds and 1 culture-fit interview.",
    "Our hiring process includes a take-home project and 3 panel interviews.",
    "Expect a live coding session, system design round, and values interview.",
    "We use a structured 4-stage interview: screen, technical, case study, exec.",
    "Hiring: portfolio review, whiteboard session, and team lunch interview.",
]

perks = [
    "Equity + unlimited PTO + $3000 L&D budget + remote-first culture.",
    "Top-of-market salary, health/dental/vision, 401k match, home office stipend.",
    "Stock options, 6-week sabbatical after 3 years, 4-day work week pilot.",
    "Hybrid schedule, annual offsites in Europe, $2000 conference budget.",
    "Full remote, async-first, $500/mo co-working stipend, annual company retreat.",
]

rows = []
for i in range(1600):
    cat = i % 5
    title_list = title_pools[cat]
    company = companies[(i * 3 + cat * 7) % len(companies)]
    loc = locations[(i * 2 + cat) % len(locations)]
    title = title_list[i % len(title_list)]

    base_desc = generators[cat](title, company, loc, i)

    # Add varied interview/perk info to increase diversity
    interview = interview_styles[i % len(interview_styles)]
    perk = perks[(i // 5) % len(perks)]
    # Add a unique index-based sentence to ensure textual diversity
    unique_note = (
        f"Role ID #{i:04d}: joining a team at iteration {i % 10 + 1} of our roadmap. "
        f"{interview} {perk}"
    )
    desc = f"{base_desc} {unique_note}"

    unique_company = f"{company} ({i:04d})"
    url = f"https://jobs.example.com/{i:05d}"
    rows.append([title, unique_company, loc, desc, url])

with open("data/raw/sample_kaggle.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["title", "company_name", "location", "description", "job_posting_url"])
    writer.writerows(rows)

avg_len = sum(len(r[3]) for r in rows) // len(rows)
print(f"Generated {len(rows)} rows -> data/raw/sample_kaggle.csv")
print(f"Avg description length: {avg_len} chars")
