from collections import defaultdict
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.db.session import get_db
from app.models.user import User
from app.models.vendor import Vendor
from app.models.invoice import Invoice, InvoiceStatus
from app.core.deps import require_vendor, require_admin
from app.schemas.vendor import VendorOnboard, VendorUpdate, VendorResponse

router = APIRouter()


@router.post("/onboard")
def onboard_vendor(
    data: VendorOnboard,
    current_user: User = Depends(require_vendor),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor profile not found")

    vendor.company_name = data.company_name
    vendor.phone = data.phone
    vendor.tax_id = data.tax_id
    vendor.business_type = data.business_type
    vendor.business_address = data.business_address
    vendor.website = data.website
    vendor.industry = data.industry
    vendor.contact_first_name = data.contact_first_name
    vendor.contact_last_name = data.contact_last_name
    vendor.contact_email = data.contact_email
    vendor.job_title = data.job_title
    vendor.department = data.department
    db.commit()
    return {"message": "Profile updated"}


@router.patch("/profile")
def update_profile(
    data: VendorUpdate,
    current_user: User = Depends(require_vendor),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor profile not found")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(vendor, field, value)

    db.commit()
    db.refresh(vendor)
    return vendor


@router.get("/profile", response_model=VendorResponse)
def get_profile(
    current_user: User = Depends(require_vendor),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor profile not found")
    return vendor


@router.get("/dashboard")
def vendor_dashboard(
    current_user: User = Depends(require_vendor),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()
    invoices = db.query(Invoice).filter(Invoice.vendor_id == vendor.id).all()

    now = datetime.now(timezone.utc)
    total_count = len(invoices)

    paid_invoices = [i for i in invoices if i.status == InvoiceStatus.paid]
    flagged_invoices = [i for i in invoices if i.status == InvoiceStatus.flagged]
    pending_invoices = [i for i in invoices if i.status == InvoiceStatus.submitted]
    overdue_invoices = [
        i for i in invoices
        if i.status not in (InvoiceStatus.paid, InvoiceStatus.rejected)
        and i.due_date
        and i.due_date.replace(tzinfo=timezone.utc) < now
    ]

    monthly_trends = defaultdict(float)
    for i in paid_invoices:
        if i.payment_date:
            key = i.payment_date.strftime("%b %Y")
            monthly_trends[key] += i.amount

    paid_count = len(paid_invoices)
    pending_count = len(pending_invoices)
    flagged_count = len(flagged_invoices)

    return {
        "first_name": vendor.contact_first_name,
        "company_name": vendor.company_name,
        "is_onboarded": vendor.is_onboarded,
        "total_invoices": total_count,
        "pending_approval_count": pending_count,
        "paid_this_month": sum(
            i.amount for i in paid_invoices
            if i.payment_date and i.payment_date.month == now.month and i.payment_date.year == now.year
        ),
        "total_amount_paid_ytd": sum(
            i.amount for i in paid_invoices
            if i.payment_date and i.payment_date.year == now.year
        ),
        "overdue_amount": sum(i.amount for i in overdue_invoices),
        "overdue_count": len(overdue_invoices),
        "payment_trends": [
            {"month": k, "amount": v} for k, v in monthly_trends.items()
        ],
        "status_distribution": {
            "paid_pct": round(paid_count / total_count * 100) if total_count else 0,
            "pending_pct": round(pending_count / total_count * 100) if total_count else 0,
            "flagged_pct": round(flagged_count / total_count * 100) if total_count else 0,
        },
        "recent_invoices": [
            {
                "id": i.id,
                "invoice_number": i.invoice_number,
                "amount": i.amount,
                "status": i.status,
                "submitted_at": i.submitted_at,
                "payment_date": i.payment_date,
            }
            for i in sorted(invoices, key=lambda x: x.submitted_at, reverse=True)[:5]
        ],
    }


@router.get("/admin/dashboard")
def admin_dashboard(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    all_invoices = db.query(Invoice).all()

    return {
        "total_vendors": db.query(Vendor).count(),
        "pending_invoices": db.query(Invoice).filter(Invoice.status == InvoiceStatus.submitted).count(),
        "pending_payments": db.query(Invoice).filter(Invoice.status == InvoiceStatus.reviewed).count(),
        "monthly_volume": sum(i.amount for i in all_invoices if i.status == InvoiceStatus.paid),
        "status_breakdown": {
            "submitted": db.query(Invoice).filter(Invoice.status == InvoiceStatus.submitted).count(),
            "reviewed": db.query(Invoice).filter(Invoice.status == InvoiceStatus.reviewed).count(),
            "funding": db.query(Invoice).filter(Invoice.status == InvoiceStatus.funding).count(),
            "paid": db.query(Invoice).filter(Invoice.status == InvoiceStatus.paid).count(),
            "rejected": db.query(Invoice).filter(Invoice.status == InvoiceStatus.rejected).count(),
            "flagged": db.query(Invoice).filter(Invoice.status == InvoiceStatus.flagged).count(),
        },
    }


@router.get("/", response_model=List[VendorResponse])
def list_vendors(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(Vendor).all()


@router.get("/{vendor_id}", response_model=VendorResponse)
def get_vendor(
    vendor_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return vendor
