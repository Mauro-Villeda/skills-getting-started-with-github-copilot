from copy import deepcopy
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    original_activities = deepcopy(activities)
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        activities.clear()
        activities.update(original_activities)


def signup_url(activity_name: str) -> str:
    return f"/activities/{quote(activity_name, safe='')}/signup"


def test_get_activities_returns_activity_data_without_caching(client):
    # Arrange
    expected_activity = "Chess Club"

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert expected_activity in response.json()
    assert set(response.json()[expected_activity]) == {
        "description",
        "schedule",
        "max_participants",
        "participants",
    }


def test_signup_adds_participant_to_activity(client):
    # Arrange
    activity_name = "Basketball Club"
    email = "new-student@mergington.edu"

    # Act
    response = client.post(signup_url(activity_name), params={"email": email})

    # Assert
    assert response.status_code == 200
    assert email in client.get("/activities").json()[activity_name]["participants"]


def test_duplicate_signup_returns_conflict_without_adding_participant_twice(client):
    # Arrange
    activity_name = "Basketball Club"
    email = "returning-student@mergington.edu"

    # Act
    first_response = client.post(signup_url(activity_name), params={"email": email})
    duplicate_response = client.post(signup_url(activity_name), params={"email": email})

    # Assert
    participants = client.get("/activities").json()[activity_name]["participants"]
    assert first_response.status_code == 200
    assert duplicate_response.status_code == 409
    assert participants.count(email) == 1


def test_signup_for_unknown_activity_returns_not_found(client):
    # Arrange
    activity_name = "Unknown Activity"

    # Act
    response = client.post(signup_url(activity_name), params={"email": "student@mergington.edu"})

    # Assert
    assert response.status_code == 404


def test_unregister_removes_participant_from_activity(client):
    # Arrange
    activity_name = "Basketball Club"
    email = "student-to-remove@mergington.edu"
    signup_response = client.post(signup_url(activity_name), params={"email": email})
    assert signup_response.status_code == 200

    # Act
    response = client.delete(signup_url(activity_name), params={"email": email})

    # Assert
    assert response.status_code == 200
    assert email not in client.get("/activities").json()[activity_name]["participants"]


def test_unregister_of_missing_participant_returns_not_found(client):
    # Arrange
    activity_name = "Basketball Club"

    # Act
    response = client.delete(
        signup_url(activity_name),
        params={"email": "not-registered@mergington.edu"},
    )

    # Assert
    assert response.status_code == 404


def test_unregister_from_unknown_activity_returns_not_found(client):
    # Arrange
    activity_name = "Unknown Activity"

    # Act
    response = client.delete(
        signup_url(activity_name),
        params={"email": "student@mergington.edu"},
    )

    # Assert
    assert response.status_code == 404
