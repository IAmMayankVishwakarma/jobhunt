import re

# Technologies relevant to the user's target roles
PRIMARY_SKILLS = [
    "php",
    "laravel",
]

SECONDARY_SKILLS = [
    "react",
    "next.js",
    "node.js",
    "express.js",
]

CORE_SKILLS = PRIMARY_SKILLS + SECONDARY_SKILLS

SUPPORTING_SKILLS = [
    "mysql",
    "javascript",
    "redis",
    "rest api",
]

# Normalize common variations returned by job APIs.
SKILL_ALIASES = {
    "reactjs": "react",
    "react.js": "react",
    "nodejs": "node.js",
    "node js": "node.js",
    "node dot js": "node.js",
    "nextjs": "next.js",
    "next js": "next.js",
    "expressjs": "express.js",
    "express js": "express.js",
    "express": "express.js",
    "restful api": "rest api",
    "restful apis": "rest api",
}

# Scoring weights. PHP and Laravel receive the highest priority.
DEVELOPMENT_ROLE_BASE_SCORE = 35
PRIMARY_SKILL_BONUS = 40
SECONDARY_SKILL_BONUS = 35
SECONDARY_SKILL_BONUS_CAP = 50
SUPPORTING_SKILL_BONUS = 5
SUPPORTING_SKILL_BONUS_CAP = 15


def _phrase_regex(phrase):
    """Build a safe, boundary-aware regex for a word or phrase."""
    parts = [re.escape(part) for part in phrase.split()]
    body = r"[\s-]+".join(parts)
    return r"(?<![a-z0-9])" + body + r"(?![a-z0-9])"


def _alias_regex(alias):
    pattern = r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])"

    # Do not let the plain "express" alias match the canonical "express.js"
    # value produced by aliases such as ExpressJS or Express JS.
    if alias == "express":
        pattern += r"(?!\.js(?![a-z0-9]))"

    return re.compile(pattern)


_ALIAS_PATTERNS = [
    (_alias_regex(alias), standard)
    for alias, standard in sorted(
        SKILL_ALIASES.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    )
]

# Unrelated role types that must be rejected based on the job title.
ROLE_EXCLUSION_RULES = [
    (
        "management/leadership",
        [
            "manager",
            "management",
            "leadership",
            "team lead",
            "tech lead",
            "technical lead",
            "engineering lead",
            "lead developer",
            "lead engineer",
            "lead",
            "architect",
            "director",
            "head of engineering",
            "vp engineering",
            "vp of engineering",
        ],
    ),
    (
        "qa/testing",
        [
            "qa",
            "q.a.",
            "quality assurance",
            "quality engineer",
            "tester",
            "testing",
            "test engineer",
            "test automation",
            "sdet",
        ],
    ),
    (
        "sales",
        [
            "sales",
            "business development",
            "account executive",
            "pre-sales",
            "presales",
        ],
    ),
    (
        "customer/technical support",
        [
            "customer support",
            "technical support",
            "support engineer",
            "helpdesk",
            "help desk",
            "service desk",
            "customer service",
            "application support",
            "it support",
        ],
    ),
    (
        "data analyst",
        [
            "data analyst",
            "data analytics",
            "data scientist",
            "business analyst",
            "bi analyst",
        ],
    ),
    (
        "infrastructure",
        [
            "infrastructure",
            "devops",
            "sysadmin",
            "system administrator",
            "network engineer",
            "site reliability",
            "sre",
        ],
    ),
]

DEV_ROLE_KEYWORDS = [
    "developer",
    "engineer",
    "programmer",
    "software development",
    "full stack",
    "backend",
    "back-end",
    "frontend",
    "front-end",
    "web development",
]

_JAVA_TITLE_PATTERNS = [
    re.compile(_phrase_regex("java")),
    re.compile(_phrase_regex("spring")),
]

_WORDPRESS_TITLE_PATTERN = re.compile(_phrase_regex("wordpress"))

_EXCLUSION_PATTERNS = [
    (
        reason,
        [re.compile(_phrase_regex(keyword)) for keyword in keywords],
    )
    for reason, keywords in ROLE_EXCLUSION_RULES
]

_DEV_ROLE_PATTERNS = [
    re.compile(_phrase_regex(keyword)) for keyword in DEV_ROLE_KEYWORDS
]


def normalize_text(text):
    text = str(text or "").lower()

    for pattern, standard in _ALIAS_PATTERNS:
        text = pattern.sub(standard, text)

    return text


def contains_skill(text, skill):
    normalized_text = normalize_text(text)
    normalized_skill = normalize_text(skill)

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(normalized_skill)
        + r"(?![a-z0-9])"
    )

    return bool(re.search(pattern, normalized_text))


def _matches_any(patterns, text):
    return any(pattern.search(text) for pattern in patterns)


def _get_core_matches(text):
    normalized = normalize_text(text)
    return [
        skill for skill in CORE_SKILLS
        if contains_skill(normalized, skill)
    ]


def _get_supporting_matches(text):
    normalized = normalize_text(text)
    return [
        skill for skill in SUPPORTING_SKILLS
        if contains_skill(normalized, skill)
    ]


def calculate_match_score(title, description="", skills=""):
    """Calculate an explainable job relevance score from 0 to 100.

    ``description`` is accepted as a separate argument for a stable interface,
    but core technology evidence intentionally comes from the title and the
    structured skills field only. Scanning the full description causes false
    positives from "nice to have" or unrelated technology mentions.
    """
    title_text = normalize_text(title)
    skills_text = normalize_text(skills)

    if not title_text.strip():
        return 0

    # Reject management, QA, sales, support, analyst and infrastructure roles.
    for _, patterns in _EXCLUSION_PATTERNS:
        if _matches_any(patterns, title_text):
            return 0

    # Require a genuine development role title.
    if not _matches_any(_DEV_ROLE_PATTERNS, title_text):
        return 0

    title_core_matches = _get_core_matches(title_text)
    evidence = f"{title_text} {skills_text}"
    core_matches = _get_core_matches(evidence)

    # Reject Java/Spring-only roles unless a target technology is explicitly
    # part of the title (a full-stack role may mention another language).
    if _matches_any(_JAVA_TITLE_PATTERNS, title_text) and not title_core_matches:
        return 0

    # Reject WordPress-only roles. A title such as "PHP WordPress Developer"
    # still qualifies through its explicit PHP/Laravel or JS stack mention.
    if _WORDPRESS_TITLE_PATTERN.search(title_text) and not title_core_matches:
        return 0

    # At least one target technology must be explicitly identified.
    if not core_matches:
        return 0

    supporting_matches = _get_supporting_matches(evidence)

    score = DEVELOPMENT_ROLE_BASE_SCORE

    if "php" in core_matches:
        score += PRIMARY_SKILL_BONUS

    if "laravel" in core_matches:
        score += PRIMARY_SKILL_BONUS

    secondary_matches = [
        skill for skill in SECONDARY_SKILLS
        if skill in core_matches
    ]
    score += min(
        len(secondary_matches) * SECONDARY_SKILL_BONUS,
        SECONDARY_SKILL_BONUS_CAP,
    )

    score += min(
        len(supporting_matches) * SUPPORTING_SKILL_BONUS,
        SUPPORTING_SKILL_BONUS_CAP,
    )

    return min(score, 100)


def get_match_category(score):

    if score >= 80:
        return "Strong Match"

    elif score >= 60:
        return "Good Match"

    elif score >= 40:
        return "Learning Opportunity"

    return "Not Relevant"
