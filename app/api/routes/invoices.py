import os
import uuid
import shutil
from datetime import date, datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
from app.models.vendor import Vendor
from app.models.invoice import Invoice, AuditLog, InvoiceStatus
from app.core.deps import require_vendor, require_admin, require_onboarded_vendor
from app.schemas.invoice import InvoiceResponse, InvoiceDetailResponse, InvoiceStatusUpdate

router = APIRouter()

UPLOAD_DIR = "uploads"
MAX_PDF_SIZE_MB = 10
MAX_PDF_BYTES = MAX_PDF_SIZE_MB * 1024 * 1024
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ── Vendor ───────────────────────────────────────────────────────────────────

@router.post("/submit", status_code=201)
async def submit_invoice(
    invoice_number: str = Form(...),
    amount: float = Form(...),
    currency: str = Form("USD"),
    due_date: date = Form(...),
    notes: Optional[str] = Form(None),
    pdf: UploadFile = File(...),
    vendor: Vendor = Depends(require_onboarded_vendor),
    db: Session = Depends(get_db),
):
    if not pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    if db.query(Invoice).filter(Invoice.invoice_number == invoice_number).first():
        raise HTTPException(status_code=400, detail="Invoice number already exists")

    contents = await pdf.read()
    if len(contents) > MAX_PDF_BYTES:
        raise HTTPException(status_code=400, detail=f"PDF must be under {MAX_PDF_SIZE_MB}MB")

    filename = f"{uuid.uuid4()}_{pdf.filename}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(contents)

    invoice = Invoice(
        vendor_id=vendor.id,
        invoice_number=invoice_number,
        amount=amount,
        currency=currency,
        due_date=due_date,
        notes=notes,
        pdf_path=filepath,
    )
    db.add(invoice)
    db.flush()
    db.add(AuditLog(invoice_id=invoice.id, action="submitted", performed_by=vendor.user.email))
    db.commit()
    return {"message": "Invoice submitted", "invoice_number": invoice_number}


@router.get("/my")
def my_invoices(
    status: Optional[InvoiceStatus] = None,
    page: int = 1,
    search: Optional[str] = None,        # search by invoice number
    from_date: Optional[date] = None,    # date range filter
    to_date: Optional[date] = None,
    page_size: int = 20,
    current_user: User = Depends(require_vendor),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()
    q = db.query(Invoice).filter(Invoice.vendor_id == vendor.id)
    if status:
        q = q.filter(Invoice.status == status)
    if search:
        q = q.filter(Invoice.invoice_number.ilike(f"%{search}%"))
    if from_date:
        q = q.filter(Invoice.submitted_at >= from_date)
    if to_date:
        q = q.filter(Invoice.submitted_at <= to_date)
    total = q.count()
    invoices = q.order_by(Invoice.submitted_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "items": invoices}


@router.get("/my/{invoice_id}", response_model=InvoiceDetailResponse)
def get_my_invoice(
    invoice_id: int,
    current_user: User = Depends(require_vendor),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()
    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id, Invoice.vendor_id == vendor.id)
        .first()
    )
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@router.get("/my/{invoice_id}/pdf")
def download_my_invoice_pdf(
    invoice_id: int,
    current_user: User = Depends(require_vendor),
    db: Session = Depends(get_db),
):
    vendor = db.query(Vendor).filter(Vendor.user_id == current_user.id).first()
    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id, Invoice.vendor_id == vendor.id)
        .first()
    )
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if not invoice.pdf_path or not os.path.exists(invoice.pdf_path):
        raise HTTPException(status_code=404, detail="PDF not found")
    return FileResponse(invoice.pdf_path, media_type="application/pdf", filename=f"{invoice.invoice_number}.pdf")


# ── Admin ─────────────────────────────────────────────────────────────────────

@router.get("/all", response_model=List[InvoiceResponse])
def list_all_invoices(
    status: Optional[InvoiceStatus] = None,
    vendor_id: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Invoice)
    if status:
        q = q.filter(Invoice.status == status)
    if vendor_id:
        q = q.filter(Invoice.vendor_id == vendor_id)
    return q.order_by(Invoice.submitted_at.desc()).offset((page - 1) * page_size).limit(page_size).all()


@router.get("/all/{invoice_id}", response_model=InvoiceDetailResponse)
def get_invoice(
    invoice_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@router.get("/all/{invoice_id}/pdf")
def download_invoice_pdf(
    invoice_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if not invoice.pdf_path or not os.path.exists(invoice.pdf_path):
        raise HTTPException(status_code=404, detail="PDF not found")
    return FileResponse(invoice.pdf_path, media_type="application/pdf", filename=f"{invoice.invoice_number}.pdf")


@router.patch("/{invoice_id}/approve")
def approve_invoice(
    invoice_id: int,
    data: InvoiceStatusUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status != InvoiceStatus.submitted:
        raise HTTPException(status_code=400, detail="Only submitted invoices can be approved")

    invoice.status = InvoiceStatus.reviewed
    db.add(AuditLog(invoice_id=invoice_id, action="approved", performed_by=admin.email, notes=data.notes))
    db.commit()
    return {"message": "Invoice approved"}


@router.patch("/{invoice_id}/reject")
def reject_invoice(
    invoice_id: int,
    data: InvoiceStatusUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status not in [InvoiceStatus.submitted, InvoiceStatus.reviewed]:
        raise HTTPException(status_code=400, detail="Invoice cannot be rejected at this stage")

    invoice.status = InvoiceStatus.rejected
    db.add(AuditLog(invoice_id=invoice_id, action="rejected", performed_by=admin.email, notes=data.notes))
    db.commit()
    return {"message": "Invoice rejected"}


@router.patch("/{invoice_id}/fund")
def fund_invoice(
    invoice_id: int,
    data: InvoiceStatusUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status != InvoiceStatus.reviewed:
        raise HTTPException(status_code=400, detail="Only reviewed invoices can be moved to funding")

    invoice.status = InvoiceStatus.funding
    db.add(AuditLog(invoice_id=invoice_id, action="funding_initiated", performed_by=admin.email, notes=data.notes))
    db.commit()
    return {"message": "Invoice moved to funding"}


@router.patch("/{invoice_id}/mark-paid")
def mark_paid(
    invoice_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status != InvoiceStatus.funding:
        raise HTTPException(status_code=400, detail="Only invoices in funding can be marked as paid")

    invoice.status = InvoiceStatus.paid
    invoice.payment_date = datetime.now(timezone.utc)
    db.add(AuditLog(invoice_id=invoice_id, action="payment_completed", performed_by=admin.email))
    db.commit()
    return {"message": "Invoice marked as paid"}
