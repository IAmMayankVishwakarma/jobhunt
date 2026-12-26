
import re

# Technologies relevant to the user's target roles
CORE_SKILLS = [
    "php",
    "laravel",
    "react",
    "next.js",
    "node.js",
    "express.js",
]

SUPPORTING_SKILLS = [
    "mysql",
    "javascript",
    "redis",
    "rest api",
]

# Normalize common variations returned by job APIs
SKILL_ALIASES = {
    "reactjs": "react",
    "react.js": "react",
    "nodejs": "node.js",
    "node js": "node.js",
    "node dot js": "node.js",
    "nextjs": "next.js",
    "express": "express.js",
    "express js": "express.js",
    "expressjs": "express.js",
    "restful api": "rest api",
    "restful apis": "rest api",
}

EXCLUDED_TITLE_KEYWORDS = [
    "manager",
    "management",
    "team lead",
    "tech lead",
    "technical lead",
    "engineering lead",
    "architect",
    "qa",
    "quality assurance",
    "tester",
    "testing",
    "java developer",
    "java engineer",
    "spring developer",
    "wordpress developer",
    "sales executive",
    "business development",
    "customer support",
    "technical support",
    "data analyst",
    "infrastructure engineer",
]

DEVELOPER_ROLE_KEYWORDS = [
    "developer",
    "engineer",
    "programmer",
    "software development",
    "full stack",
    "full-stack",
    "backend",
    "back-end",
    "frontend",
    "front-end",
    "web development",
]


def normalize_text(text):
    text = str(text or "").lower()

    for alias, standard in SKILL_ALIASES.items():
        text = re.sub(
            r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])",
            standard,
            text,
        )

    return text


def contains_skill(text, skill):
    text = normalize_text(text)
    skill = normalize_text(skill)

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(skill)
        + r"(?![a-z0-9])"
    )

    return bool(re.search(pattern, text))


def calculate_match_score(title, description="", skills=""):

    title = normalize_text(title)
    skills = normalize_text(skills)

    # Reject management, leadership, QA and unrelated roles
    if any(keyword in title for keyword in EXCLUDED_TITLE_KEYWORDS):
        return 0

    # Require a genuine development role
    if not any(keyword in title for keyword in DEVELOPER_ROLE_KEYWORDS):
        return 0

    # Important: match technologies against the title and
    # structured skills field, NOT the entire job description.
    evidence = f"{title} {skills}"

    core_matches = [
        skill for skill in CORE_SKILLS
        if contains_skill(evidence, skill)
    ]

    # At least one target technology must be explicitly identified
    if not core_matches:
        return 0

    supporting_matches = [
        skill for skill in SUPPORTING_SKILLS
        if contains_skill(evidence, skill)
    ]

    score = 30

    # PHP / Laravel receive the highest priority
    if "php" in core_matches:
        score += 25

    if "laravel" in core_matches:
        score += 25

    # React / Next.js / Node.js / Express.js
    secondary_matches = [
        skill for skill in ["react", "next.js", "node.js", "express.js"]
        if skill in core_matches
    ]

    score += min(len(secondary_matches) * 30, 45)

    # Supporting technologies
    score += min(len(supporting_matches) * 5, 15)

    return min(score, 100)


def get_match_category(score):

    if score >= 80:
        return "Strong Match"

    elif score >= 60:
        return "Good Match"

    elif score >= 40:
        return "Learning Opportunity"

    return "Not Relevant"
