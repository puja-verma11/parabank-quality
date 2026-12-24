import re
import uuid
from dataclasses import dataclass

import httpx
from faker import Faker

from parabank_quality.models import Address, Payee

WEBSITE_URL = "http://localhost:8081/parabank"
fake = Faker()


@dataclass
class NewUser:
    username: str
    password: str
    first_name: str
    last_name: str
    city: str


def register_new_user(attempts: int = 3) -> NewUser:
    """Makes up a fake customer, registers them on the ParaBank website, and returns their details.

    BUG-06: about 1 sign-up in 150, ParaBank wrongly answers "This username already exists"
    for a brand-new username (the user is NOT created). Registering is only test setup here,
    so we try again with a fresh username instead of failing an unrelated test.
    """
    for attempt in range(1, attempts + 1):
        try:
            return _register_once()
        except RuntimeError:
            if attempt == attempts:
                raise


def _register_once() -> NewUser:
    user = NewUser(
        username=f"user_{uuid.uuid4().hex[:12]}",  # random and unique; max 20 chars (BUG-03)
        password="Pass1234",
        first_name=fake.first_name(),
        last_name=fake.last_name(),
        city=fake.city(),
    )
    form = {
        "customer.firstName": user.first_name,
        "customer.lastName": user.last_name,
        "customer.address.street": fake.street_address(),
        "customer.address.city": user.city,
        "customer.address.state": fake.state_abbr(),
        "customer.address.zipCode": fake.zipcode(),
        "customer.phoneNumber": fake.numerify("###-###-####"),
        "customer.ssn": fake.numerify("###-##-####"),
        "customer.username": user.username,
        "customer.password": user.password,
        "repeatedPassword": user.password,
    }
    with httpx.Client(base_url=WEBSITE_URL) as browser:
        browser.get("/register.htm")                        # open the sign-up page
        page = browser.post("/register.htm", data=form)     # submit the form
    if "account was created successfully" not in page.text:
        errors = re.findall(r'class="error"[^>]*>([^<]+)', page.text)   # ParaBank's red error messages
        raise RuntimeError(f"Could not register {user.username}: {errors or page.text[:300]}")
    return user

def new_payee() -> Payee:
    """A made-up company to pay a bill to."""
    return Payee(
        name=fake.company(),
        address=Address(
            street=fake.street_address(),
            city=fake.city(),
            state=fake.state_abbr(),
            zipCode=fake.zipcode(),
        ),
        phoneNumber=fake.numerify("###-###-####"),
        accountNumber=int(fake.numerify("#####")),
    )
