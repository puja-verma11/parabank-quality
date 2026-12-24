"""Transfers. The golden rule of banking: money is never created or lost."""

from decimal import Decimal

import allure
import httpx
import pytest

from parabank_quality.client import ParaBankClient
from parabank_quality.models import Account, Customer

pytestmark = pytest.mark.p1   # every test in this file is P1


@pytest.mark.tr("TR-06")
@pytest.mark.parametrize("amount", ["0.01", "100.00", "exact balance"])
def test_transfer_moves_the_same_amount(
    client: ParaBankClient, checking_account: Account, savings_account: Account, amount: str
):
    """
    Scenario Outline: A transfer takes money from one account and adds the same amount to the other
      Given a customer with a checking and a savings account
      When the customer transfers <amount> from checking to savings
      Then checking goes down by <amount>
      And savings goes up by <amount>

      Examples: 0.01 (smallest amount) | 100.00 (normal) | exact balance (empties the account)
    """
    with allure.step("Given a customer with a checking and a savings account"):
        checking_before = client.get_account(checking_account.id).balance
        savings_before = client.get_account(savings_account.id).balance
        amount = checking_before if amount == "exact balance" else Decimal(amount)

    with allure.step(f"When the customer transfers {amount} from checking to savings"):
        client.transfer(checking_account.id, savings_account.id, amount)

    with allure.step(f"Then checking goes down by {amount}"):
        assert client.get_account(checking_account.id).balance == checking_before - amount

    with allure.step(f"And savings goes up by {amount}"):
        assert client.get_account(savings_account.id).balance == savings_before + amount


@pytest.mark.tr("TR-07")
@pytest.mark.parametrize(
    "amount",
    [
        pytest.param("0", marks=pytest.mark.xfail(reason="BUG-02: a $0 transfer is accepted")),
        pytest.param("-5", marks=pytest.mark.xfail(reason="BUG-02: a negative transfer is accepted")),
        "abc",
    ],
)
def test_transfer_rejects_invalid_amounts(
    client: ParaBankClient, checking_account: Account, savings_account: Account, amount: str
):
    """
    Scenario Outline: A transfer with an invalid amount is rejected and moves no money
      Given a customer with a checking and a savings account
      When the customer tries to transfer <amount>
      Then ParaBank rejects the transfer
      And no money has moved

      Examples: 0 | -5 | abc
    """
    with allure.step("Given a customer with a checking and a savings account"):
        checking_before = client.get_account(checking_account.id).balance

    with allure.step(f"When the customer tries to transfer {amount}"):
        with pytest.raises(httpx.HTTPStatusError) as error:
            client.transfer(checking_account.id, savings_account.id, amount)

    with allure.step("Then ParaBank rejects the transfer"):
        assert 400 <= error.value.response.status_code < 500   # any "client error" status

    with allure.step("And no money has moved"):
        assert client.get_account(checking_account.id).balance == checking_before


@pytest.mark.tr("TR-08")
def test_total_of_all_balances_is_unchanged_after_internal_transfer(
    client: ParaBankClient, customer: Customer, checking_account: Account, savings_account: Account
):
    """
    Scenario: Moving money between your own accounts doesn't change your total
      Given a customer with a checking and a savings account
      When the customer transfers 42.17 from checking to savings
      Then the total of all the customer's balances is the same as before
    """
    with allure.step("Given a customer with a checking and a savings account"):
        total_before = sum(a.balance for a in client.get_accounts(customer.id))

    with allure.step("When the customer transfers 42.17 from checking to savings"):
        client.transfer(checking_account.id, savings_account.id, Decimal("42.17"))

    with allure.step("Then the total of all the customer's balances is the same as before"):
        total_after = sum(a.balance for a in client.get_accounts(customer.id))
        assert total_after == total_before


@pytest.mark.tr("TR-11")
def test_transfer_appears_exactly_once_in_each_history(
    client: ParaBankClient, checking_account: Account, savings_account: Account
):
    """
    Scenario: A transfer shows up exactly once in each account's history
      Given a customer with a checking and a savings account
      When the customer transfers 13.37 from checking to savings
      Then checking's history has exactly one Debit of 13.37
      And savings' history has exactly one Credit of 13.37
    """
    amount = Decimal("13.37")   # an unusual amount, so it's easy to find

    with allure.step("Given a customer with a checking and a savings account"):
        pass   # done by the fixtures

    with allure.step(f"When the customer transfers {amount} from checking to savings"):
        client.transfer(checking_account.id, savings_account.id, amount)

    with allure.step(f"Then checking's history has exactly one Debit of {amount}"):
        sent = client.find_transactions_by_amount(checking_account.id, amount)
        assert [(t.type, t.amount) for t in sent] == [("Debit", amount)]

    with allure.step(f"And savings' history has exactly one Credit of {amount}"):
        received = client.find_transactions_by_amount(savings_account.id, amount)
        assert [(t.type, t.amount) for t in received] == [("Credit", amount)]
