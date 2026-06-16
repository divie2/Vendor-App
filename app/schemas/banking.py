from typing import Optional, Literal
from pydantic import BaseModel


class BankingSetup(BaseModel):
    bank_name: str
    account_type: str
    routing_number: Optional[str] = None
    account_number: str
    country_type: Literal["ACH", "SWIFT", "NIP", "PESALINK"]
    bank_code: Optional[str] = None        # required for NIP + PESALINK
    swift_code: Optional[str] = None       # required for SWIFT
    authorized_test_deposit: bool


class BankingResponse(BaseModel):
    id: int
    bank_name: str
    account_type: str
    country_type: str
    is_verified: bool
    bank_code: Optional[str] = None
    swift_code: Optional[str] = None

    model_config = {"from_attributes": True}
