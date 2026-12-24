from datetime import datetime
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

class Transaction(BaseModel):
    id: int
    accountId: int
    type: str          # "Debit" (money out) or "Credit" (money in)
    date: datetime     # ParaBank sends milliseconds since 1970; Pydantic turns it into a date
    amount: Decimal
    description: str


class Payee(BaseModel):
    """Who a bill is paid to (sent in the bill pay request body)."""
    name: str
    address: Address
    phoneNumber: str
    accountNumber: int


class BillPayResult(BaseModel):
    payeeName: str
    amount: Decimal
    accountId: int


class LoanResponse(BaseModel):
    responseDate: datetime
    loanProviderName: str
    approved: bool
    accountId: int | None = None   # the new loan account, only when approved
    message: str | None = None     # the reason, only when denied
