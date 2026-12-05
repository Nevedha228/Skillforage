"""Add new columns/tables without dropping existing user data."""
from sqlalchemy import inspect, text
from app.database.database import engine, Base


_SQLITE_COLUMNS = {
    "user_projects": [
        ("demo_url", "VARCHAR(500)"),
        ("milestone_state", "JSON"),
        ("verification_status", "VARCHAR(50)"),
        ("verification_feedback", "JSON"),
        ("skills_verified", "JSON"),
    ],
    "interview_sessions": [
        ("session_token", "VARCHAR(64)"),
        ("mode", "VARCHAR(20)"),
        ("preferred_language", "VARCHAR(40)"),
        ("duration_minutes", "INTEGER"),
        ("communication_scores", "JSON"),
        ("status", "VARCHAR(30)"),
    ],
    "user_resumes": [
        ("extraction_status", "VARCHAR(40)"),
        ("extraction_notes", "VARCHAR(2000)"),
        ("score_components", "JSON"),
        ("target_role", "VARCHAR(100)"),
        ("file_name", "VARCHAR(255)"),
    ],
    "challenges": [
        ("difficulty", "VARCHAR(40)"),
        ("topic", "VARCHAR(100)"),
        ("languages", "JSON"),
        ("starter_code", "JSON"),
        ("test_cases", "JSON"),
        ("input_format", "VARCHAR(2000)"),
        ("output_format", "VARCHAR(2000)"),
        ("constraints_text", "VARCHAR(2000)"),
        ("sample_io", "JSON"),
        ("explanation", "VARCHAR(4000)"),
        ("function_contract", "VARCHAR(2000)"),
    ],
}


def ensure_schema():
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    dialect = engine.dialect.name
    with engine.begin() as conn:
        for table, columns in _SQLITE_COLUMNS.items():
            if table not in inspector.get_table_names():
                continue
            existing = {c["name"] for c in inspector.get_columns(table)}
            for name, coltype in columns:
                if name in existing:
                    continue
                if dialect == "sqlite":
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {coltype}"))
                else:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {name} {coltype}"))
