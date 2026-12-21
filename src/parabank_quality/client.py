import httpx

from parabank_quality.models import Account, Customer

BASE_URL = "http://localhost:8081/parabank/services/bank"


class ParaBankClient:
    def __init__(self):
        # Like curl's -H "Accept: application/json", but set once for every call
        self.http = httpx.Client(base_url=BASE_URL, headers={"Accept": "application/json"})

    def login(self, username: str, password: str) -> Customer:
        response = self.http.get(f"/login/{username}/{password}")   # GET request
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
