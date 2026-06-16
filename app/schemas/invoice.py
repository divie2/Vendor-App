from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.invoice import InvoiceStatus


class InvoiceResponse(BaseModel):
    id: int
    invoice_number: str
    amount: float
    currency: str
    due_date: datetime
    status: InvoiceStatus
    notes: Optional[str]
    submitted_at: datetime
    payment_date: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AuditLogResponse(BaseModel):
    action: str
    performed_by: str
    notes: Optional[str]
    timestamp: datetime

    model_config = {"from_attributes": True}


class InvoiceDetailResponse(InvoiceResponse):
    audit_logs: list[AuditLogResponse] = []


class InvoiceStatusUpdate(BaseModel):
    notes: Optional[str] = None
