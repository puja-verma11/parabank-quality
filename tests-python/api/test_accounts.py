import allure
import pytest

from parabank_quality.client import ParaBankClient
from parabank_quality.data import NewUser, register_new_user


@pytest.mark.p1
@pytest.mark.tr("TR-04")
def test_customer_sees_only_their_own_accounts(client: ParaBankClient, new_user: NewUser):
    """
    Scenario: A customer sees only their own accounts
      Given two newly registered customers
      When each customer asks for their accounts
      Then the customer has exactly 1 account
      And every account belongs to the customer
      And no account is shared with the other customer
    """
    
    with allure.step("Given two newly registered customers"):
        me = client.login(new_user.username, new_user.password)
        other_user = register_new_user()
        other = client.login(other_user.username, other_user.password)

    with allure.step("When each customer asks for their accounts"):
        my_accounts = client.get_accounts(me.id)
        other_accounts = client.get_accounts(other.id)

    with allure.step("Then the customer has exactly 1 account"):
        assert len(my_accounts) == 1

    with allure.step("And every account belongs to the customer"):
        assert all(a.customerId == me.id for a in my_accounts)

    with allure.step("And no account is shared with the other customer"):
        my_ids = {a.id for a in my_accounts}
        other_ids = {a.id for a in other_accounts}
        assert my_ids.isdisjoint(other_ids)