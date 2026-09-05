from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass(frozen=True)
class RoleProfile:
    name: str
    aliases: List[str]
    core_skills: List[str]
    common_tools: List[str]
    typical_responsibilities: List[str]
    nice_to_have: List[str]
    entry_level_signals: List[str]


ROLE_PROFILES: Dict[str, RoleProfile] = {
    "software engineer": RoleProfile(
        name="Software Engineer",
        aliases=["SWE", "Software Developer", "Software Engineer"],
        core_skills=["data structures", "algorithms", "software design", "debugging", "testing"],
        common_tools=["Python", "Java", "C++", "JavaScript", "Git", "SQL", "Docker"],
        typical_responsibilities=["build software", "debug systems", "write tests", "review code", "ship features"],
        nice_to_have=["cloud", "CI/CD", "system design", "observability"],
        entry_level_signals=["projects", "internships", "DSA", "Git", "APIs"],
    ),
    "backend engineer": RoleProfile(
        name="Backend Engineer",
        aliases=["Backend Developer", "Server-side Engineer", "Backend Software Engineer"],
        core_skills=["API design", "databases", "distributed systems", "authentication", "testing"],
        common_tools=["Python", "Java", "Node.js", "FastAPI", "Django", "PostgreSQL", "Redis", "Docker"],
        typical_responsibilities=["build APIs", "design backend services", "optimize databases", "integrate services"],
        nice_to_have=["Kafka", "AWS", "GCP", "Kubernetes", "microservices"],
        entry_level_signals=["REST APIs", "SQL", "backend projects", "authentication"],
    ),
    "frontend engineer": RoleProfile(
        name="Frontend Engineer",
        aliases=["Frontend Developer", "UI Engineer", "Web Developer"],
        core_skills=["component design", "responsive UI", "state management", "accessibility", "testing"],
        common_tools=["JavaScript", "TypeScript", "React", "Next.js", "CSS", "HTML", "Git"],
        typical_responsibilities=["build UI", "consume APIs", "optimize web performance", "test frontend features"],
        nice_to_have=["Figma", "React Native", "Web Performance", "accessibility"],
        entry_level_signals=["React projects", "responsive interfaces", "JavaScript/TypeScript"],
    ),
    "full stack engineer": RoleProfile(
        name="Full Stack Engineer",
        aliases=["Full Stack Developer", "Full-Stack Engineer"],
        core_skills=["frontend development", "backend development", "API design", "databases", "testing"],
        common_tools=["JavaScript", "TypeScript", "React", "Node.js", "Python", "SQL", "Docker"],
        typical_responsibilities=["build end-to-end features", "connect frontend and backend", "deploy web applications"],
        nice_to_have=["AWS", "Next.js", "PostgreSQL", "CI/CD"],
        entry_level_signals=["full-stack projects", "REST APIs", "web apps"],
    ),
    "data scientist": RoleProfile(
        name="Data Scientist",
        aliases=["Data Analyst", "Applied Data Scientist"],
        core_skills=["statistics", "data analysis", "machine learning", "experimentation", "visualization"],
        common_tools=["Python", "pandas", "NumPy", "scikit-learn", "SQL", "Jupyter"],
        typical_responsibilities=["analyze data", "build models", "run experiments", "communicate insights"],
        nice_to_have=["Spark", "PyTorch", "TensorFlow", "dbt", "Tableau"],
        entry_level_signals=["ML projects", "statistics", "SQL", "Python"],
    ),
    "machine learning engineer": RoleProfile(
        name="Machine Learning Engineer",
        aliases=["MLE", "ML Engineer", "Applied ML Engineer"],
        core_skills=["machine learning", "model evaluation", "data pipelines", "deployment", "software engineering"],
        common_tools=["Python", "PyTorch", "TensorFlow", "scikit-learn", "Docker", "SQL", "FastAPI"],
        typical_responsibilities=["train models", "build inference services", "evaluate models", "ship ML systems"],
        nice_to_have=["Kubernetes", "AWS", "feature stores", "MLflow", "vector databases"],
        entry_level_signals=["ML projects", "model deployment", "Python", "APIs"],
    ),
    "devops engineer": RoleProfile(
        name="DevOps Engineer",
        aliases=["Platform Engineer", "Site Reliability Engineer", "SRE"],
        core_skills=["Linux", "CI/CD", "infrastructure", "monitoring", "automation", "networking"],
        common_tools=["Docker", "Kubernetes", "GitHub Actions", "Terraform", "AWS", "Linux"],
        typical_responsibilities=["automate deployments", "manage infrastructure", "monitor systems", "improve reliability"],
        nice_to_have=["Prometheus", "Grafana", "Helm", "Ansible"],
        entry_level_signals=["CI/CD projects", "containers", "cloud", "Linux"],
    ),
    "cybersecurity analyst": RoleProfile(
        name="Cybersecurity Analyst",
        aliases=["Security Analyst", "SOC Analyst"],
        core_skills=["network security", "incident response", "threat analysis", "security fundamentals"],
        common_tools=["Linux", "Wireshark", "SIEM", "Python", "Burp Suite"],
        typical_responsibilities=["monitor alerts", "investigate incidents", "analyze logs", "document findings"],
        nice_to_have=["Splunk", "AWS Security", "SIEM", "penetration testing"],
        entry_level_signals=["security labs", "CTFs", "networking", "Linux"],
    ),
    "product manager": RoleProfile(
        name="Product Manager",
        aliases=["PM", "Associate Product Manager", "Product Owner"],
        core_skills=["product strategy", "user research", "prioritization", "roadmapping", "analytics"],
        common_tools=["Jira", "Notion", "Figma", "SQL", "analytics tools"],
        typical_responsibilities=["define requirements", "prioritize roadmap", "coordinate teams", "measure outcomes"],
        nice_to_have=["A/B testing", "growth", "market research"],
        entry_level_signals=["product projects", "analytics", "cross-functional leadership"],
    ),
    "technical product manager": RoleProfile(
        name="Technical Product Manager",
        aliases=["Technical PM", "TPM", "Technical Product Manager"],
        core_skills=["product management", "technical communication", "APIs", "system understanding", "analytics"],
        common_tools=["Jira", "Figma", "SQL", "Postman", "Git"],
        typical_responsibilities=["translate technical needs", "define specs", "work with engineering", "own product outcomes"],
        nice_to_have=["cloud", "architecture", "experimentation"],
        entry_level_signals=["technical projects", "leadership", "APIs", "data"],
    ),
    "software developer intern": RoleProfile(
        name="Software Developer Intern",
        aliases=["SDE Intern", "Software Intern", "Developer Intern"],
        core_skills=["programming", "data structures", "debugging", "Git", "testing"],
        common_tools=["Python", "Java", "C++", "JavaScript", "SQL", "Git"],
        typical_responsibilities=["implement features", "fix bugs", "write tests", "learn codebase conventions"],
        nice_to_have=["Docker", "cloud", "CI/CD"],
        entry_level_signals=["projects", "coursework", "DSA", "GitHub"],
    ),
    "business analyst": RoleProfile(
        name="Business Analyst",
        aliases=["Business Intelligence Analyst", "BI Analyst"],
        core_skills=["data analysis", "requirements gathering", "process analysis", "communication"],
        common_tools=["Excel", "SQL", "Power BI", "Tableau", "Python"],
        typical_responsibilities=["analyze business data", "document requirements", "build reports", "support decisions"],
        nice_to_have=["statistics", "automation", "data modeling"],
        entry_level_signals=["SQL", "dashboards", "analytics projects"],
    ),
}


def canonical_role_name(role: str) -> str:
    query = role.strip().lower()
    if query in ROLE_PROFILES:
        return query

    for key, profile in ROLE_PROFILES.items():
        candidates = [profile.name.lower(), *(a.lower() for a in profile.aliases)]
        if query in candidates:
            return key

    for key, profile in ROLE_PROFILES.items():
        if any(query in candidate or candidate in query for candidate in [key, profile.name.lower()]):
            return key

    raise KeyError(
        f"Unknown role '{role}'. Available roles: {', '.join(available_roles())}"
    )


def available_roles() -> List[str]:
    return [profile.name for profile in ROLE_PROFILES.values()]


def role_catalog_for_prompt() -> List[dict]:
    return [asdict(profile) for profile in ROLE_PROFILES.values()]


def get_role_profile(role: str) -> RoleProfile:
    return ROLE_PROFILES[canonical_role_name(role)]
