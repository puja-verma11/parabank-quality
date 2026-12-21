

from parabank_quality.client import ParaBankClient
from parabank_quality.data import NewUser, register_new_user


def test_customer_sees_only_their_own_accounts(client: ParaBankClient, new_user: NewUser):   # TR-04
    # Arrange: two different customers
    me = client.login(new_user.username, new_user.password)
    print(f"my customer id = {me.id}")
    other_user = register_new_user()
    other = client.login(other_user.username, other_user.password)
    print(f"other customer id = {other.id}")

    my_accounts = client.get_accounts(me.id)
    other_accounts = client.get_accounts(other.id)

    assert len(my_accounts) == 1                                  
    assert all(a.customerId == me.id for a in my_accounts)        
    my_ids = {a.id for a in my_accounts}
    other_ids = {a.id for a in other_accounts}
    assert my_ids.isdisjoint(other_ids)                           # No account number appears in both my list and the other customer's list.
