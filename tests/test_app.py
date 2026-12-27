import pytest

from src.app import activities

NEW_EMAIL = "new.student@mergington.edu"


# GET /

def test_root_redirects_to_static_index(client):
    # Arrange
    expected_location = "/static/index.html"

    # Act
    response = client.get("/", follow_redirects=False)

    # Assert
    assert response.status_code in (302, 307)
    assert response.headers["location"] == expected_location


# GET /activities

def test_get_activities_returns_all_activities(client):
    # Arrange
    expected_names = set(activities.keys())

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert set(response.json().keys()) == expected_names
    assert len(expected_names) == 9


def test_get_activities_returns_expected_fields(client):
    # Arrange
    expected_fields = {"description", "schedule", "max_participants", "participants"}

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    for details in response.json().values():
        assert set(details.keys()) == expected_fields


# POST /activities/{activity_name}/signup

def test_signup_adds_participant(client):
    # Arrange
    activity_name = "Art Studio"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup", params={"email": NEW_EMAIL}
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {NEW_EMAIL} for {activity_name}"}
    assert NEW_EMAIL in activities[activity_name]["participants"]


def test_signup_supports_activity_names_with_spaces(client):
    # Arrange
    activity_name = "Chess Club"

    # Act
    response = client.post(
        "/activities/Chess%20Club/signup", params={"email": NEW_EMAIL}
    )

    # Assert
    assert response.status_code == 200
    assert NEW_EMAIL in activities[activity_name]["participants"]


def test_signup_returns_404_when_activity_does_not_exist(client):
    # Arrange
    activity_name = "Unknown Club"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup", params={"email": NEW_EMAIL}
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}


def test_signup_returns_400_when_student_already_registered(client):
    # Arrange
    activity_name = "Chess Club"
    existing_email = activities[activity_name]["participants"][0]
    participants_before = list(activities[activity_name]["participants"])

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup", params={"email": existing_email}
    )

    # Assert
    assert response.status_code == 400
    assert response.json() == {"detail": "Student is already signed up"}
    assert activities[activity_name]["participants"] == participants_before


def test_signup_returns_422_when_email_is_missing(client):
    # Arrange
    activity_name = "Chess Club"

    # Act
    response = client.post(f"/activities/{activity_name}/signup")

    # Assert
    assert response.status_code == 422


@pytest.mark.xfail(
    strict=True, reason="The app does not validate max_participants yet"
)
def test_signup_returns_400_when_activity_is_full(client):
    # Arrange
    activity_name = "Art Studio"
    activity = activities[activity_name]
    activity["participants"] = [
        f"student{i}@mergington.edu" for i in range(activity["max_participants"])
    ]

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup", params={"email": NEW_EMAIL}
    )

    # Assert
    assert response.status_code == 400
    assert NEW_EMAIL not in activity["participants"]


# DELETE /activities/{activity_name}/signup

def test_unregister_removes_participant(client):
    # Arrange
    activity_name = "Chess Club"
    email = activities[activity_name]["participants"][0]

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup", params={"email": email}
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from {activity_name}"}
    assert email not in activities[activity_name]["participants"]


def test_unregister_returns_404_when_activity_does_not_exist(client):
    # Arrange
    activity_name = "Unknown Club"

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup", params={"email": NEW_EMAIL}
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}


def test_unregister_returns_404_when_student_is_not_signed_up(client):
    # Arrange
    activity_name = "Chess Club"

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup", params={"email": NEW_EMAIL}
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {
        "detail": "Student is not signed up for this activity"
    }


def test_student_can_sign_up_again_after_unregistering(client):
    # Arrange
    activity_name = "Art Studio"
    url = f"/activities/{activity_name}/signup"
    client.post(url, params={"email": NEW_EMAIL})
    client.delete(url, params={"email": NEW_EMAIL})

    # Act
    response = client.post(url, params={"email": NEW_EMAIL})

    # Assert
    assert response.status_code == 200
    assert activities[activity_name]["participants"].count(NEW_EMAIL) == 1


# State isolation between tests

def test_state_changes_are_visible_within_a_test(client):
    # Arrange
    activity_name = "Art Studio"

    # Act
    client.post(f"/activities/{activity_name}/signup", params={"email": NEW_EMAIL})

    # Assert
    assert NEW_EMAIL in client.get("/activities").json()[activity_name]["participants"]


def test_state_is_reset_between_tests(client):
    # Arrange
    activity_name = "Art Studio"

    # Act
    response = client.get("/activities")

    # Assert
    assert NEW_EMAIL not in response.json()[activity_name]["participants"]
