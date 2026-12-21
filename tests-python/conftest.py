import pytest

from parabank_quality.client import ParaBankClient
from parabank_quality.data import register_new_user


@pytest.fixture
def client():
    return ParaBankClient()


@pytest.fixture
def new_user():
    return register_new_user()