"""Loans: approved or denied by ParaBank's rules.

Rules seen by testing the API with a new customer who has $515.50:
- down payment more than the balance      -> denied: error.insufficient.funds.for.down.payment
- loan amount more than about 5x balance  -> denied: error.insufficient.funds
The exact amount cutoff (about $2,583) isn't documented, so the table stays well away from it.
"""

from decimal import Decimal

import allure
import pytest

from parabank_quality.client import ParaBankClient
from parabank_quality.models import Account, Customer

DECISION_TABLE = [
    # amount,  down payment, approved?, reason when denied
    ("100",    "10",     True,  None),
    ("100",    "515.50", True,  None),                                        # down payment = exact balance
    ("100",    "515.51", False, "error.insufficient.funds.for.down.payment"),  # balance + 0.01
    ("1000",   "100",    True,  None),
    ("10000",  "100",    False, "error.insufficient.funds"),
    ("100000", "515",    False, "error.insufficient.funds"),
]


@pytest.mark.p2
@pytest.mark.tr("TR-10")
@pytest.mark.parametrize("amount, down_payment, approved, reason", DECISION_TABLE)
def test_loan_decision_table(
    client: ParaBankClient,
    customer: Customer,
    checking_account: Account,
    amount: str,
    down_payment: str,
    approved: bool,
    reason: str | None,
):
    """
    Scenario Outline: A loan is approved or denied according to the decision table
      Given a new customer with 515.50 in checking
      When the customer asks for a loan of <amount> with a down payment of <down_payment>
      Then the loan is <approved> with reason <reason>
      And an approved loan opens a LOAN account for the customer
    """
    with allure.step("Given a new customer with 515.50 in checking"):
        assert checking_account.balance == Decimal("515.50")

    with allure.step(f"When the customer asks for a loan of {amount} with a down payment of {down_payment}"):
        result = client.request_loan(customer.id, amount, down_payment, checking_account.id)

    with allure.step(f"Then the loan is {'approved' if approved else 'denied'} with reason {reason}"):
        assert result.approved is approved
        assert result.message == reason

    with allure.step("And an approved loan opens a LOAN account for the customer"):
        if approved:
            loan = client.get_account(result.accountId)
            assert loan.type == "LOAN"
            assert loan.customerId == customer.id
        else:
            assert result.accountId is None
