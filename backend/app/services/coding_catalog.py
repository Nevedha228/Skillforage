"""Coding problem catalogue: merges the data files, builds student starter templates and syncs the DB.

Reference solutions (``starter_code`` in the data files) are kept server-side only. Students receive
empty templates built by ``starter_for``.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List

if TYPE_CHECKING:  # pragma: no cover
    from sqlalchemy.orm import Session

from app.data.coding_problems import CODING_PROBLEMS
from app.data.coding_problems_extra import EXTRA_CODING_PROBLEMS

DIFFICULTY_ORDER = ["Basic", "Easy", "Medium", "Hard", "Advanced"]
DIFFICULTY_DEFINITIONS = {
    "Basic": "Single concept, a few lines: input/output, a simple loop or condition.",
    "Easy": "One core idea with straightforward edge cases (arrays, strings, simple maps).",
    "Medium": "Needs a known technique (recursion, hashing, binary search, stacks, OOP design).",
    "Hard": "Combines techniques or needs an efficient algorithm (BFS, dynamic programming).",
    "Advanced": "Requires an optimised algorithm and careful complexity analysis.",
}

_STUBS = {
    "python": "# Read the input described in the problem from standard input (input() / sys.stdin)\n"
              "# and print the answer to standard output.\n\n",
    "java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        // Read the input described in the problem and print the answer.\n    }\n}\n",
    "c": "#include <stdio.h>\n\nint main(void) {\n    /* Read the input with scanf and print the answer with printf. */\n    return 0;\n}\n",
}


def starter_for(language: str) -> str:
    return _STUBS[language]


def all_problems() -> List[Dict[str, Any]]:
    seen, merged = set(), []
    for p in list(CODING_PROBLEMS) + list(EXTRA_CODING_PROBLEMS):
        if p["slug"] in seen:
            raise ValueError(f"Duplicate coding problem slug: {p['slug']}")
        seen.add(p["slug"])
        merged.append(p)
    return merged


def reference_solution(problem: Dict[str, Any], language: str) -> str:
    return problem["starter_code"][language]


def sync_catalog(db: Session) -> int:
    """Insert missing problems and refresh existing ones from the data files. Never deletes rows.

    Returns the number of newly inserted problems.
    """
    from app.models import CodingProblem  # local import keeps this module importable without a DB

    existing = {row.slug: row for row in db.query(CodingProblem).all()}
    added = 0
    for p in all_problems():
        fields = dict(
            title=p["title"], difficulty=p["difficulty"], topic=p["topic"], tags=p.get("tags", []),
            statement=p["statement"], input_format=p.get("input_format", ""),
            output_format=p.get("output_format", ""), constraints_text=p.get("constraints_text", ""),
            sample_io=p.get("sample_io", []), explanation=p.get("explanation", ""), hints=p.get("hints", []),
            solution_explanation=p.get("solution_explanation", ""),
            starter_code={lang: starter_for(lang) for lang in p["languages"]},  # templates, NOT solutions
            test_cases=p["test_cases"], languages=p["languages"], xp_reward=p.get("xp_reward", 10),
            time_limit_seconds=p.get("time_limit_seconds", 2.0),
            memory_limit_kb=p.get("memory_limit_kb", 128000), is_active=True,
        )
        row = existing.get(p["slug"])
        if row is None:
            db.add(CodingProblem(slug=p["slug"], **fields))
            added += 1
        else:
            for key, value in fields.items():
                setattr(row, key, value)
    db.commit()
    return added
