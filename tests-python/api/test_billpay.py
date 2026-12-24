"""Bill pay: paying a company (payee) from your account."""

from decimal import Decimal

import allure
import pytest

from parabank_quality.client import ParaBankClient
from parabank_quality.data import new_payee
from parabank_quality.models import Account


@pytest.mark.p1
@pytest.mark.tr("TR-09")
def test_bill_pay_lowers_balance_and_records_a_transaction(client: ParaBankClient, checking_account: Account):
    """
    Scenario: Paying a bill lowers the balance and records a transaction
      Given a customer with a checking account
      And a payee (a company to pay)
      When the customer pays the payee 25.50
      Then the reply confirms the payee, the amount and the account
      And the balance goes down by 25.50
      And the history shows one Debit "Bill Payment to <payee>"
    """
    amount = Decimal("25.50")

    with allure.step("Given a customer with a checking account"):
        balance_before = client.get_account(checking_account.id).balance

    with allure.step("And a payee (a company to pay)"):
        payee = new_payee()

    with allure.step(f"When the customer pays {payee.name} {amount}"):
        result = client.bill_pay(checking_account.id, amount, payee)

    with allure.step("Then the reply confirms the payee, the amount and the account"):
        assert result.payeeName == payee.name
        assert result.amount == amount
        assert result.accountId == checking_account.id

    with allure.step(f"And the balance goes down by {amount}"):
        assert client.get_account(checking_account.id).balance == balance_before - amount

    with allure.step(f'And the history shows one Debit "Bill Payment to {payee.name}"'):
        [transaction] = client.find_transactions_by_amount(checking_account.id, amount)   # exactly one
        assert transaction.type == "Debit"
        assert transaction.description == f"Bill Payment to {payee.name}"
