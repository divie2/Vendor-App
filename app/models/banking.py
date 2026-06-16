from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.db.base import Base


class BankingInfo(Base):
    __tablename__ = "banking_info"

    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), unique=True, nullable=False)
    bank_name = Column(String, nullable=False)
    account_type = Column(String, nullable=False)   # Checking or Savings
    encrypted_routing = Column(String, nullable=True)
    encrypted_account = Column(String, nullable=False)
    country_type = Column(String, nullable=False, default="ACH")  # Domestic or International
    swift_code	 = Column(String, nullable=True)  # Required for international accounts
    authorized_test_deposit = Column(Boolean, default=False)
    bank_code = Column(String, nullable=True)
  
    
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    vendor = relationship("Vendor", back_populates="banking")
