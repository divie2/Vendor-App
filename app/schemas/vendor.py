from pydantic import BaseModel, EmailStr
from typing import Optional


class VendorOnboard(BaseModel):
    company_name: str
    tax_id: str
    business_type: str
    business_address: str
    website: Optional[str] = None
    industry: str
    contact_first_name: str
    contact_last_name: str
    contact_email: EmailStr
    phone: str
    job_title: Optional[str] = None
    department: Optional[str] = None


class VendorUpdate(BaseModel):
    company_name: Optional[str] = None
    tax_id: Optional[str] = None
    business_type: Optional[str] = None
    business_address: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    contact_first_name: Optional[str] = None
    contact_last_name: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    phone: Optional[str] = None
    job_title: Optional[str] = None
    department: Optional[str] = None


class VendorResponse(BaseModel):
    id: int
    company_name: Optional[str] = None
    tax_id: Optional[str] = None
    business_type: Optional[str] = None
    business_address: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    contact_first_name: Optional[str] = None
    contact_last_name: Optional[str] = None
    contact_email: Optional[str] = None
    phone: Optional[str] = None
    job_title: Optional[str] = None
    department: Optional[str] = None
    is_onboarded: bool = False

    model_config = {"from_attributes": True}
