import httpx
import pytest


def test_valid_login_returns_the_customer(client, new_user):       # TR-01
    customer = client.login(new_user.username, new_user.password)

    assert customer.firstName == new_user.first_name    # expected = what we registered
    assert customer.lastName == new_user.last_name
    assert customer.address.city == new_user.city
    assert client.get_customer(customer.id) == customer  


def test_wrong_password_is_rejected(client, new_user):              # TR-02
    with pytest.raises(httpx.HTTPStatusError) as error:
        client.login(new_user.username, "wrong-password")

    assert error.value.response.status_code == 400
    assert error.value.response.text == "Invalid username and/or password"