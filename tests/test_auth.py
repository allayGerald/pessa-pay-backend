import pytest

pytestmark = pytest.mark.django_db


def test_otp_send_and_verify_returns_tokens(api):
    send = api.post("/api/v1/auth/otp/send", {"phone": "+255713000111"}, format="json")
    assert send.status_code == 200
    body = send.json()
    assert body["success"] is True
    code = body["data"]["debug_code"]

    verify = api.post(
        "/api/v1/auth/otp/verify",
        {"phone": "+255713000111", "otp": code, "purpose": "signup"},
        format="json",
    )
    assert verify.status_code == 200
    data = verify.json()["data"]
    assert "access_token" in data and "refresh_token" in data


def test_login_with_wrong_pin_returns_envelope_error(api, user):
    res = api.post("/api/v1/auth/login", {"phone": user.phone, "pin_hash": "9999"}, format="json")
    assert res.status_code == 401
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "invalid_credentials"


def test_login_success(api, user):
    res = api.post("/api/v1/auth/login", {"phone": user.phone, "pin_hash": "1234"}, format="json")
    assert res.status_code == 200
    assert res.json()["data"]["access_token"]


def test_profile_requires_auth(api):
    res = api.get("/api/v1/profile")
    assert res.status_code == 401
