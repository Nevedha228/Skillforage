def test_career_journey_requires_authentication(client):
    response = client.get("/api/v1/career-journey")
    assert response.status_code == 401


def test_career_journey_returns_evidence_based_metrics(client, create_test_user):
    user, token = create_test_user("journey_user", "journey_user@college.edu")
    client.cookies.set("sf_session", token)
    response = client.get("/api/v1/career-journey")
    assert response.status_code == 200
    data = response.json()
    assert data["has_target_role"] is True
    assert data["target_role"] == "sde"
    assert 0 <= data["readiness_percentage"] <= 100
    assert data["weights"] == {"skills": 35, "roadmap": 25, "projects": 25, "interviews": 15}
    assert "disclaimer" in data
    assert isinstance(data["skill_evidence"], list)


def test_career_journey_missions_are_navigation_not_fake_rewards(client, create_test_user):
    _, token = create_test_user("mission_user", "mission_user@college.edu")
    client.cookies.set("sf_session", token)
    response = client.get("/api/v1/career-journey/missions")
    assert response.status_code == 200
    missions = response.json()["missions"]
    assert len(missions) == 3
    assert all(m["route"].startswith("/") for m in missions)
    assert all(m["status"] == "recommended" for m in missions)


def test_switching_target_role_preserves_each_journey(client, create_test_user, db_session):
    from app.models import UserCareerJourney

    user, token = create_test_user("role_switch_user", "role_switch_user@college.edu")
    client.cookies.set("sf_session", token)
    first = client.post("/api/v1/careers/set-target", json={"role_id": "data-scientist"})
    assert first.status_code == 200
    second = client.post("/api/v1/careers/set-target", json={"role_id": "sde"})
    assert second.status_code == 200
    journeys = db_session.query(UserCareerJourney).filter(UserCareerJourney.user_id == user.id).all()
    assert {j.role_id for j in journeys} == {"data-scientist", "sde"}
