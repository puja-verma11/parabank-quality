import allure
import httpx
import pytest

from parabank_quality.client import ParaBankClient
from parabank_quality.data import NewUser

pytestmark = pytest.mark.p1   # every test in this file is P1


@pytest.mark.tr("TR-01")
def test_valid_login_returns_the_customer(client: ParaBankClient, new_user: NewUser):
    """
    Scenario: Valid login returns the customer
      Given a newly registered customer
      When the customer logs in with the correct password
      Then the returned details match what was registered
      And the customer details endpoint returns the same customer
    """
    with allure.step("Given a newly registered customer"):
        pass  # done by the new_user fixture in conftest.py

    with allure.step("When the customer logs in with the correct password"):
        customer = client.login(new_user.username, new_user.password)

    with allure.step("Then the returned details match what was registered"):
        assert customer.firstName == new_user.first_name
        assert customer.lastName == new_user.last_name
        assert customer.address.city == new_user.city

    with allure.step("And the customer details endpoint returns the same customer"):
        assert client.get_customer(customer.id) == customer


@pytest.mark.tr("TR-02")
def test_wrong_password_is_rejected(client: ParaBankClient, new_user: NewUser):
    """
    Scenario: Wrong password is rejected
      Given a newly registered customer
      When the customer logs in with a wrong password
      Then the login is rejected with status 400
      And the message is "Invalid username and/or password"
    """
    with allure.step("Given a newly registered customer"):
        pass  # done by the new_user fixture in conftest.py

    with allure.step("When the customer logs in with a wrong password"):
        with pytest.raises(httpx.HTTPStatusError) as error:
            client.login(new_user.username, "wrong-password")

    with allure.step("Then the login is rejected with status 400"):
        assert error.value.response.status_code == 400

    with allure.step('And the message is "Invalid username and/or password"'):
        assert error.value.response.text == "Invalid username and/or password"