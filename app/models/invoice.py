import enum
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Text, Boolean, Enum, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.db.base import Base


class InvoiceStatus(str, enum.Enum):
    submitted = "submitted"
    reviewed = "reviewed"
    funding = "funding"
    paid = "paid"
    rejected = "rejected"
    flagged = "flagged"



class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=False)
    invoice_number = Column(String, unique=True, nullable=False, index=True)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="USD")
    due_date = Column(DateTime, nullable=False)
    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.submitted, nullable=False)
    pdf_path = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    submitted_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    payment_date = Column(DateTime, nullable=True)  # set when marked paid
    vendor = relationship("Vendor", back_populates="invoices")
    audit_logs = relationship("AuditLog", back_populates="invoice")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    action = Column(String, nullable=False)       # submitted, approved, rejected, paid
    performed_by = Column(String, nullable=False)  # user email
    notes = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    invoice = relationship("Invoice", back_populates="audit_logs")
