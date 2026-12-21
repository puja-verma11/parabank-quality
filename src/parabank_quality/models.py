from decimal import Decimal
from pydantic import BaseModel


class Address(BaseModel):
    street : str
    city : str 
    state : str 
    zipCode : str
    

class Customer(BaseModel):
    id: int
    firstName : str
    lastName : str
    address : Address
    phoneNumber : str
    ssn : str
    
class Account(BaseModel):
    id: int
    customerId : int
    type : str
    balance : Decimal