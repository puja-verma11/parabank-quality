import uuid
from dataclasses import dataclass

import httpx
from faker import Faker

WEBSITE_URL = "http://localhost:8081/parabank"
fake = Faker()


@dataclass
class NewUser:
    username: str
    password: str
    first_name: str
    last_name: str
    city: str


def register_new_user() -> NewUser:
    """Makes up a fake customer, registers them on the ParaBank website, and returns their details."""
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
    assert "account was created successfully" in page.text, f"could not register {user.username}"
    return user