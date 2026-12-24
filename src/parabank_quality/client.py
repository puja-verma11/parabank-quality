import httpx

from parabank_quality.models import (
    Account,
    BillPayResult,
    Customer,
    LoanResponse,
    Payee,
    Transaction,
)

CHECKING = 0   # account types ParaBank expects in newAccountType
SAVINGS = 1

BASE_URL = "http://localhost:8081/parabank/services/bank"


class ParaBankClient:
    def __init__(self):
        # Like curl's -H "Accept: application/json", but set once for every call
        self.http = httpx.Client(base_url=BASE_URL, headers={"Accept": "application/json"})
        self.last_request: httpx.Request | None = None   # lets a test look at the URL that was sent

    def login(self, username: str, password: str) -> Customer:
        response = self.http.get(f"/login/{username}/{password}")   # GET request
        self.last_request = response.request
        response.raise_for_status()                                 # stop if ParaBank says error
        return Customer.model_validate_json(response.text)          # check the JSON with your model

    def get_account(self, account_id: int) -> Account:
        response = self.http.get(f"/accounts/{account_id}")
        response.raise_for_status()
        return Account.model_validate_json(response.text)
    
    def get_customer(self, customer_id: int) -> Customer:
        response = self.http.get(f"/customers/{customer_id}")
        response.raise_for_status()
        return Customer.model_validate_json(response.text)
    
    def get_accounts(self , customer_id: int) -> list[Account]:
        response = self.http.get(f"/customers/{customer_id}/accounts")
        response.raise_for_status()
        return [Account.model_validate(account) for account in response.json()]
    
    def create_account(self, customer_id: int, account_type: int, from_account_id: int) -> Account:
        params = {"customerId": customer_id, "newAccountType": account_type, "fromAccountId": from_account_id}
        response = self.http.post("/createAccount", params=params)
        response.raise_for_status()
        return Account.model_validate_json(response.text)

    def transfer(self, from_account_id: int, to_account_id: int, amount) -> str:
        """Moves money. Returns ParaBank's text reply, e.g. 'Successfully transferred $10 ...'."""
        params = {"fromAccountId": from_account_id, "toAccountId": to_account_id, "amount": str(amount)}
        response = self.http.post("/transfer", params=params)
        response.raise_for_status()
        return response.text

    def bill_pay(self, account_id: int, amount, payee: Payee) -> BillPayResult:
        params = {"accountId": account_id, "amount": str(amount)}
        response = self.http.post("/billpay", params=params, json=payee.model_dump())   # payee goes in the body
        response.raise_for_status()
        return BillPayResult.model_validate_json(response.text)

    def get_transactions(self, account_id: int) -> list[Transaction]:
        response = self.http.get(f"/accounts/{account_id}/transactions")
        response.raise_for_status()
        return [Transaction.model_validate(t) for t in response.json()]

    def find_transactions_by_amount(self, account_id: int, amount) -> list[Transaction]:
        response = self.http.get(f"/accounts/{account_id}/transactions/amount/{amount}")
        response.raise_for_status()
        return [Transaction.model_validate(t) for t in response.json()]

    def request_loan(self, customer_id: int, amount, down_payment, from_account_id: int) -> LoanResponse:
        params = {
            "customerId": customer_id,
            "amount": str(amount),
            "downPayment": str(down_payment),
            "fromAccountId": from_account_id,
        }
        response = self.http.post("/requestLoan", params=params)
        response.raise_for_status()
        return LoanResponse.model_validate_json(response.text)
