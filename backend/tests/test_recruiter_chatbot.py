import pytest
from app.models import RecruiterSession, UserResume, UserProject, UserRoadmap

def test_recruiter_context_preview(client, create_test_user, db_session):
    user, token = create_test_user("chatbot_user_preview", "cb_preview@test.com")

    # Add resume data
    resume = UserResume(
        user_id=user.id,
        raw_text="Experienced in Python, React, and SQL database optimization.",
        structured_data={
            "skills": ["Python", "React", "SQL", "FastAPI"],
            "education": [{"degree": "B.Tech. Computer Science", "details": "GPA 8.8"}],
            "projects": [{"title": "Career Platform", "description": "Built using React and FastAPI"}],
        },
        ats_score_estimate=82,
        ats_feedback={"strengths": ["Clear technical stack"]},
    )
    db_session.add(resume)
    db_session.commit()

    headers = {"Authorization": f"Bearer {token}"}
    res = client.get("/api/v1/recruiter/context-preview", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["has_resume"] is True
    assert "Python" in data["resume_skills"]
    assert "React" in data["resume_skills"]


def test_create_recruiter_session_all_modes(client, create_test_user):
    user, token = create_test_user("chatbot_user_modes", "cb_modes@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    modes = ["hr", "technical", "project", "resume", "job_specific", "screening"]
    for mode in modes:
        payload = {
            "mode": mode,
            "target_role": "Full Stack Engineer",
            "difficulty": "Intermediate",
            "job_description": "We are seeking a Full Stack Engineer experienced with React and FastAPI." if mode == "job_specific" else None,
            "context_options": {
                "use_resume": True,
                "use_assessments": True,
                "use_projects": True,
                "use_career_goal": True,
            }
        }
        res = client.post("/api/v1/recruiter/sessions", json=payload, headers=headers)
        assert res.status_code == 200, f"Failed for mode {mode}: {res.text}"
        data = res.json()
        assert data["mode"] == mode
        assert data["status"] == "in_progress"
        assert len(data["messages"]) == 1
        assert data["messages"][0]["sender"] == "recruiter"
        assert "Welcome to SkillForage AI" in data["messages"][0]["text"]


def test_recruiter_multi_turn_conversation_and_evaluation(client, create_test_user):
    user, token = create_test_user("chatbot_user_turns", "cb_turns@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Start technical session
    start_res = client.post("/api/v1/recruiter/sessions", json={
        "mode": "technical",
        "target_role": "Backend Developer",
        "difficulty": "Intermediate"
    }, headers=headers)
    assert start_res.status_code == 200
    session_id = start_res.json()["session_id"]

    # 2. Candidate sends rich answer mentioning React and FastAPI
    msg_payload = {
        "message": "I developed a career guidance platform using React and FastAPI. React handles the frontend UI, and FastAPI handles the backend REST APIs."
    }
    msg_res = client.post(f"/api/v1/recruiter/sessions/{session_id}/messages", json=msg_payload, headers=headers)
    assert msg_res.status_code == 200
    msg_data = msg_res.json()
    assert msg_data["sender"] == "recruiter"
    assert msg_data["current_turn"] == 1
    assert msg_data["session_status"] == "in_progress"
    # Verify evaluation
    evaluation = msg_data["evaluation"]
    assert evaluation is not None
    assert evaluation["communication_score"] > 50
    assert evaluation["technical_score"] is not None
    assert "what_went_well" in evaluation
    assert "improvement_tip" in evaluation
    # Context-aware follow-up question
    assert "react" in msg_data["text"].lower() or "fastapi" in msg_data["text"].lower() or "api" in msg_data["text"].lower()


def test_recruiter_clarification_handling(client, create_test_user):
    user, token = create_test_user("chatbot_user_clarify", "cb_clarify@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    start_res = client.post("/api/v1/recruiter/sessions", json={"mode": "hr"}, headers=headers)
    session_id = start_res.json()["session_id"]

    # Candidate asks what STAR means
    res = client.post(
        f"/api/v1/recruiter/sessions/{session_id}/messages",
        json={"message": "Could you explain what the STAR method means?"},
        headers=headers
    )
    assert res.status_code == 200
    data = res.json()
    assert "Situation" in data["text"]
    assert "Task" in data["text"]
    assert "Action" in data["text"]
    assert "Result" in data["text"]


def test_recruiter_end_session_and_report_generation(client, create_test_user, db_session):
    user, token = create_test_user("chatbot_user_report", "cb_report@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Add dummy roadmap for gap test
    roadmap = UserRoadmap(
        user_id=user.id,
        target_role="sde",
        target_role_title="Software Development Engineer",
        version=1,
        year_emphasis="Year 2 Core",
        weekly_hours=10.0,
        phases=[{"id": "p1", "title": "Phase 1: Foundations", "tasks": []}],
        completed_task_ids=[],
    )
    db_session.add(roadmap)
    db_session.commit()

    # Start session
    start_res = client.post("/api/v1/recruiter/sessions", json={"mode": "project", "target_role": "Full Stack"}, headers=headers)
    session_id = start_res.json()["session_id"]

    # Send one answer
    client.post(
        f"/api/v1/recruiter/sessions/{session_id}/messages",
        json={"message": "We built a microservices project using Docker and Python. I designed the database schema with PostgreSQL and normalized tables to prevent redundancy."},
        headers=headers
    )

    # End session
    end_res = client.post(f"/api/v1/recruiter/sessions/{session_id}/end", headers=headers)
    assert end_res.status_code == 200
    session_data = end_res.json()
    assert session_data["status"] == "completed"
    report = session_data["report"]
    assert report is not None
    assert "overall_readiness_score" in report
    assert "communication_score" in report
    assert "technical_score" in report
    assert "demonstrated_strengths" in report
    assert "concepts_requiring_improvement" in report
    assert "recommended_lessons" in report
    assert "recommended_challenges" in report
    assert "recommended_youtube" in report
    assert "next_practice_recommendation" in report

    # Test adding identified gap to roadmap
    gap_res = client.post(
        f"/api/v1/recruiter/sessions/{session_id}/add-roadmap-gap",
        json={"skill_name": "Docker Containerization"},
        headers=headers
    )
    assert gap_res.status_code == 200
    gap_data = gap_res.json()
    assert gap_data["success"] is True
    assert "Docker Containerization" in gap_data["message"]


def test_recruiter_session_privacy_and_authorization(client, create_test_user):
    user1, token1 = create_test_user("cb_user_rec_1", "cbrec1@test.com")
    user2, token2 = create_test_user("cb_user_rec_2", "cbrec2@test.com")

    # User 1 creates session
    start_res = client.post(
        "/api/v1/recruiter/sessions",
        json={"mode": "technical"},
        headers={"Authorization": f"Bearer {token1}"}
    )
    session_id = start_res.json()["session_id"]

    # User 2 tries to access User 1's session
    get_res = client.get(
        f"/api/v1/recruiter/sessions/{session_id}",
        headers={"Authorization": f"Bearer {token2}"}
    )
    assert get_res.status_code == 404

    # User 2 tries to post message to User 1's session
    post_res = client.post(
        f"/api/v1/recruiter/sessions/{session_id}/messages",
        json={"message": "Hacking into your interview"},
        headers={"Authorization": f"Bearer {token2}"}
    )
    assert post_res.status_code == 404
