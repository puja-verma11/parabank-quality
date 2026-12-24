import allure
import pytest

from parabank_quality.client import SAVINGS, ParaBankClient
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
       
       
@pytest.mark.p2
@pytest.mark.tr("TR-05")
def test_opening_savings_takes_starting_money_from_source(client: ParaBankClient, new_user: NewUser):
    """
    Scenario: Opening a savings account takes the starting money from the source account
      Given a newly registered customer with one checking account
      When the customer opens a savings account funded from checking
      Then the new account is a savings account owned by the customer
      And it holds a starting deposit
      And the checking account went down by exactly that deposit
    """
    with allure.step("Given a newly registered customer with one checking account"):
        me = client.login(new_user.username, new_user.password)
        checking = client.get_accounts(me.id)[0]
        checking_before = checking.balance

    with allure.step("When the customer opens a savings account funded from checking"):
        new = client.create_account(me.id, SAVINGS, checking.id)

    with allure.step("Then the new account is a savings account owned by the customer"):
        savings = client.get_account(new.id)  # read it again: the create reply is wrong (BUG-04)
        assert savings.type == "SAVINGS"
        assert savings.customerId == me.id

    with allure.step("And it holds a starting deposit"):
        assert savings.balance > 0

    with allure.step("And the checking account went down by exactly that deposit"):
        checking_after = client.get_account(checking.id).balance
        assert checking_before - checking_after == savings.balance


@pytest.mark.p3
@pytest.mark.tr("TR-05")
@pytest.mark.xfail(reason="BUG-04: createAccount reply shows balance 0, the real balance is the deposit")
def test_create_account_reply_shows_the_real_balance(client: ParaBankClient, new_user: NewUser):
    """
    Scenario: The createAccount reply shows the real balance
      Given a newly registered customer
      When the customer opens a savings account
      Then the balance in the reply equals the balance ParaBank stored
    """
    with allure.step("Given a newly registered customer"):
        me = client.login(new_user.username, new_user.password)
        checking = client.get_accounts(me.id)[0]

    with allure.step("When the customer opens a savings account"):
        new = client.create_account(me.id, SAVINGS, checking.id)

    with allure.step("Then the balance in the reply equals the balance ParaBank stored"):
        assert new.balance == client.get_account(new.id).balance
