LEARNING_PATHS = {
    "Python": {
        "skill": "Python",
        "prerequisites": ["Basic computer literacy", "Logical thinking"],
        "stages": [
            {"id": "beginner", "title": "Beginner lessons", "skills": ["syntax", "variables", "control flow"]},
            {"id": "practice", "title": "Practice", "skills": ["functions", "lists", "debugging"]},
            {"id": "intermediate", "title": "Intermediate lessons", "skills": ["oop", "modules", "files"]},
            {"id": "mini_project", "title": "Mini project", "skills": ["cli tool or API"]},
            {"id": "assessment", "title": "Assessment", "skills": ["Python assessment"]},
            {"id": "verification", "title": "Skill verification", "skills": ["evidenced Python work"]},
        ],
    },
    "Java": {
        "skill": "Java",
        "prerequisites": ["Programming basics"],
        "stages": [
            {"id": "beginner", "title": "Beginner lessons", "skills": ["JVM", "types", "classes"]},
            {"id": "practice", "title": "Practice", "skills": ["methods", "arrays"]},
            {"id": "intermediate", "title": "Intermediate lessons", "skills": ["collections", "exceptions"]},
            {"id": "mini_project", "title": "Mini project", "skills": ["console or Spring starter"]},
            {"id": "assessment", "title": "Assessment", "skills": ["Java assessment"]},
            {"id": "verification", "title": "Skill verification", "skills": ["evidenced Java work"]},
        ],
    },
    "DSA": {
        "skill": "DSA",
        "prerequisites": ["Any programming language"],
        "stages": [
            {"id": "beginner", "title": "Beginner lessons", "skills": ["arrays", "complexity"]},
            {"id": "practice", "title": "Practice", "skills": ["searching", "sorting"]},
            {"id": "intermediate", "title": "Intermediate lessons", "skills": ["stacks", "trees", "graphs"]},
            {"id": "mini_project", "title": "Mini project", "skills": ["visualizer or judge problems"]},
            {"id": "assessment", "title": "Assessment", "skills": ["DSA assessment"]},
            {"id": "verification", "title": "Skill verification", "skills": ["solved challenges"]},
        ],
    },
    "SQL": {
        "skill": "SQL",
        "prerequisites": ["Relational data concepts"],
        "stages": [
            {"id": "beginner", "title": "Beginner lessons", "skills": ["SELECT", "WHERE"]},
            {"id": "practice", "title": "Practice", "skills": ["JOIN", "GROUP BY"]},
            {"id": "intermediate", "title": "Intermediate lessons", "skills": ["indexes", "transactions"]},
            {"id": "mini_project", "title": "Mini project", "skills": ["schema + queries"]},
            {"id": "assessment", "title": "Assessment", "skills": ["SQL assessment"]},
            {"id": "verification", "title": "Skill verification", "skills": ["evidenced SQL work"]},
        ],
    },
    "Web": {
        "skill": "Web Development",
        "prerequisites": ["HTML familiarity helps"],
        "stages": [
            {"id": "beginner", "title": "Beginner lessons", "skills": ["HTML", "CSS"]},
            {"id": "practice", "title": "Practice", "skills": ["JavaScript DOM"]},
            {"id": "intermediate", "title": "Intermediate lessons", "skills": ["APIs", "React or backend"]},
            {"id": "mini_project", "title": "Mini project", "skills": ["deployed page or app"]},
            {"id": "assessment", "title": "Assessment", "skills": ["Web assessment"]},
            {"id": "verification", "title": "Skill verification", "skills": ["live demo"]},
        ],
    },
}


def path_for_skill(skill: str):
    if not skill:
        return LEARNING_PATHS["Python"]
    key = skill.strip()
    if key in LEARNING_PATHS:
        return LEARNING_PATHS[key]
    for k, v in LEARNING_PATHS.items():
        if k.lower() in key.lower() or key.lower() in k.lower():
            return v
    return {
        "skill": skill,
        "prerequisites": ["Related fundamentals"],
        "stages": LEARNING_PATHS["Python"]["stages"],
    }
