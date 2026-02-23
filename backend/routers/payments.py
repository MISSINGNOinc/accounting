"""Vendor payments: create payment and link to posted invoices."""
from datetime import datetime as dt

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import get_project_id_checked, require_ap_manage
from backend.database import get_db
from backend.models.payment import Payment, payment_invoices
from backend.models.invoice import Invoice

router = APIRouter(prefix="/payments", tags=["payments"])


class PaymentCreateBody(BaseModel):
    payment_date: str
    method: str
    invoice_ids: list[int]


@router.get("")
async def list_payments(
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """List all payments for the project with invoice counts and totals."""
    result = await db.execute(
        select(Payment)
        .where(Payment.project_id == project_id)
        .order_by(Payment.payment_date.desc())
    )
    payments = result.scalars().all()
    out = []
    for p in payments:
        count_result = await db.execute(
            select(payment_invoices.c.invoice_id).where(payment_invoices.c.payment_id == p.id)
        )
        count = len(count_result.all())
        out.append({
            "id": p.id,
            "project_id": p.project_id,
            "payment_date": str(p.payment_date),
            "method": p.method,
            "total": str(p.total),
            "created_at": p.created_at.isoformat(),
            "invoice_count": count,
        })
    return out


@router.post("")
async def create_payment(
    body: PaymentCreateBody,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_ap_manage),
):
    """Create a payment and link it to the given posted invoices."""
    payment_date = body.payment_date
    method = body.method
    invoice_ids = body.invoice_ids
    if not invoice_ids:
        raise HTTPException(status_code=400, detail="At least one invoice is required")
    result = await db.execute(
        select(Invoice).where(
            Invoice.id.in_(invoice_ids),
            Invoice.project_id == project_id,
        )
    )
    invoices = result.scalars().all()
    if len(invoices) != len(invoice_ids):
        raise HTTPException(status_code=400, detail="One or more invoices not found or wrong project")
    for inv in invoices:
        if inv.status != "posted":
            raise HTTPException(
                status_code=400,
                detail=f"Invoice {inv.invoice_number} is not posted",
            )
    try:
        payment_date_parsed = dt.strptime(payment_date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="payment_date must be YYYY-MM-DD")
    total = sum(inv.amount for inv in invoices)
    p = Payment(
        project_id=project_id,
        payment_date=payment_date_parsed,
        method=method,
        total=total,
    )
    db.add(p)
    await db.flush()
    for iid in invoice_ids:
        await db.execute(insert(payment_invoices).values(payment_id=p.id, invoice_id=iid))
    await db.commit()
    await db.refresh(p)
    return {"id": p.id, "payment_date": str(p.payment_date), "method": p.method, "total": str(p.total), "invoice_ids": invoice_ids}


@router.get("/{payment_id}")
async def get_payment(
    payment_id: int,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """Get a payment and its linked invoice ids."""
    result = await db.execute(
        select(Payment).where(Payment.id == payment_id, Payment.project_id == project_id)
    )
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=404, detail="Payment not found")
    inv_result = await db.execute(
        select(payment_invoices.c.invoice_id).where(payment_invoices.c.payment_id == p.id)
    )
    invoice_ids = [r[0] for r in inv_result.all()]
    return {
        "id": p.id,
        "project_id": p.project_id,
        "payment_date": str(p.payment_date),
        "method": p.method,
        "total": str(p.total),
        "created_at": p.created_at.isoformat(),
        "invoice_ids": invoice_ids,
    }
