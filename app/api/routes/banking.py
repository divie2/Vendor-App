from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.models.vendor import Vendor
from app.models.banking import BankingInfo
from app.core.deps import require_vendor
from app.core.encryption import encrypt
from app.schemas.banking import BankingSetup, BankingResponse

router = APIRouter()


@router.post("/setup", response_model=BankingResponse, status_code=201)
def setup_banking(
    data: BankingSetup,
    current_user: User = Depends(require_vendor),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()

    if not vendor.company_name:
        raise HTTPException(
            status_code=400,
            detail="Complete your company profile before setting up banking",
        )
    
    # Rule 1: the authorization checkbox must be ticked
    if not data.authorized_test_deposit:
        raise HTTPException(
            status_code=400,
            detail="You must authorize the test deposit to proceed",
        )

    # Rule 2: SWIFT requires a swift_code
    if data.country_type == "SWIFT" and not data.swift_code:
        raise HTTPException(
            status_code=400,
            detail="SWIFT code is required for international transfers",
        )

    # Rule 3: NIP and PESALINK require a bank code
    if data.country_type in ("NIP", "PESALINK") and not data.bank_code:
        raise HTTPException(400, detail="Bank code is required for NIP and PESALINK transfers")


    if db.query(BankingInfo).filter(BankingInfo.vendor_id == vendor.id).first():
        raise HTTPException(status_code=400, detail="Banking info already set up. Use the update endpoint.")

    banking = BankingInfo(
        vendor_id=vendor.id,
        bank_name=data.bank_name,
        account_type=data.account_type,
        encrypted_routing=encrypt(data.routing_number) if data.routing_number else None,
        encrypted_account=encrypt(data.account_number),
        country_type=data.country_type,
        swift_code=data.swift_code,
        authorized_test_deposit=data.authorized_test_deposit,
        bank_code=data.bank_code,
    )
    db.add(banking)
    vendor.is_onboarded = True
    db.commit()
    db.refresh(banking)
    return banking


@router.get("/", response_model=BankingResponse)
def get_banking(
    current_user: User = Depends(require_vendor),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()
    banking = db.query(BankingInfo).filter(BankingInfo.vendor_id == vendor.id).first()
    if not banking:
        raise HTTPException(status_code=404, detail="No banking info found")
    return banking


@router.put("/update", response_model=BankingResponse)
def update_banking(
    data: BankingSetup,
    current_user: User = Depends(require_vendor),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()
    banking = db.query(BankingInfo).filter(BankingInfo.vendor_id == vendor.id).first()
    if not banking:
        raise HTTPException(status_code=404, detail="No banking info found. Use the setup endpoint first.")

    # Rule 3: NIP and PESALINK require a bank code
    if data.country_type in ("NIP", "PESALINK") and not data.bank_code:
        raise HTTPException(400, detail="Bank code is required for NIP and PESALINK transfers")

    banking.bank_name = data.bank_name
    banking.account_type = data.account_type
    banking.encrypted_routing = encrypt(data.routing_number) if data.routing_number else None
    banking.encrypted_account = encrypt(data.account_number)
    banking.country_type = data.country_type
    banking.swift_code = data.swift_code
    banking.authorized_test_deposit = data.authorized_test_deposit
    banking.is_verified = False  # reset on any update
    banking.bank_code = data.bank_code

    db.commit()
    db.refresh(banking)
    return banking
