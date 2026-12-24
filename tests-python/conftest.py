import pytest

from parabank_quality.client import SAVINGS, ParaBankClient
from parabank_quality.data import NewUser, register_new_user
from parabank_quality.models import Account, Customer


@pytest.fixture
def client():
    return ParaBankClient()


@pytest.fixture
def new_user() -> NewUser:
    """A brand-new registered customer's sign-up details (username, password, name...)."""
    return register_new_user()


@pytest.fixture
def customer(client: ParaBankClient, new_user: NewUser) -> Customer:
    """The new customer, logged in."""
    return client.login(new_user.username, new_user.password)


@pytest.fixture
def checking_account(client: ParaBankClient, customer: Customer) -> Account:
    """The checking account ParaBank opens at sign-up (starts with $515.50)."""
    return client.get_accounts(customer.id)[0]


@pytest.fixture
def savings_account(client: ParaBankClient, customer: Customer, checking_account: Account) -> Account:
    """A savings account opened from checking. Read again after creating (BUG-04)."""
    new = client.create_account(customer.id, SAVINGS, checking_account.id)
    return client.get_account(new.id)
