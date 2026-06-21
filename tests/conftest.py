import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import issue_tokens


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def user(db):
    u = User.objects.create(phone="+255712000001", name="Test User", phone_verified=True)
    u.set_pin("1234")
    u.save()
    return u


@pytest.fixture
def auth_api(api, user):
    tokens = issue_tokens(user)
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access_token']}")
    return api


@pytest.fixture
def staff(db):
    u = User.objects.create(phone="+255700000099", name="Ops", is_staff=True)
    u.set_pin("1234")
    u.save()
    return u


@pytest.fixture
def staff_api(api, staff):
    tokens = issue_tokens(staff)
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access_token']}")
    return api
