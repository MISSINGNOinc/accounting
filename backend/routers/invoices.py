from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.database import get_db
from backend.models.base import LedgerSourceType, LedgerTransaction
from backend.models.invoice import Invoice, InvoiceLine
from backend.models.payment import Payment, payment_invoices
from backend.models.purchase_order import PurchaseOrder, PurchaseOrderLine
from backend.models.vendor import Vendor
from backend.schemas.invoices import (
    InvoiceCreate,
    InvoicePostBody,
    InvoiceResponse,
    InvoiceReverseBody,
    InvoiceUpdate,
)
from backend.auth import get_project_id_checked, require_ap_manage
from backend.services.ledger import create_ledger_transaction
from backend.services.period import assert_period_editable

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.get("", response_model=list[InvoiceResponse])
async def invoices_list(
    vendor_id: int | None = Query(None),
    status: str | None = Query(None, description="Filter by status: draft, posted, reversed"),
    search: str | None = Query(None, description="Search invoice number, description, or vendor name"),
    due_date_from: str | None = Query(None, alias="due_date_from"),
    due_date_to: str | None = Query(None, alias="due_date_to"),
    effective_date_from: str | None = Query(None, alias="effective_date_from"),
    effective_date_to: str | None = Query(None, alias="effective_date_to"),
    posted_date_from: str | None = Query(None, alias="posted_date_from"),
    posted_date_to: str | None = Query(None, alias="posted_date_to"),
    paid_only: bool | None = Query(None, description="If true, only return invoices that have been paid"),
    unpaid_only: bool | None = Query(None, description="If true, only return invoices with no payment"),
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    q = (
        select(Invoice)
        .where(Invoice.project_id == project_id)
        .order_by(Invoice.created_at.desc())
        .options(
            selectinload(Invoice.lines),
            selectinload(Invoice.ledger_transaction),
        )
    )
    if paid_only:
        q = q.join(payment_invoices, payment_invoices.c.invoice_id == Invoice.id).distinct()
    if unpaid_only:
        q = q.outerjoin(payment_invoices, payment_invoices.c.invoice_id == Invoice.id).where(
            payment_invoices.c.invoice_id.is_(None)
        )
    if vendor_id is not None:
        q = q.where(Invoice.vendor_id == vendor_id)
    if status is not None:
        q = q.where(Invoice.status == status)
    if search and search.strip():
        term = f"%{search.strip()}%"
        q = q.outerjoin(
            Vendor,
            (Invoice.vendor_id == Vendor.id) & (Vendor.project_id == project_id),
        ).where(
            or_(
                Invoice.invoice_number.ilike(term),
                Invoice.description.ilike(term),
                Vendor.name.ilike(term),
            )
        )
    if due_date_from is not None:
        q = q.where(Invoice.due_date >= due_date_from)
    if due_date_to is not None:
        q = q.where(Invoice.due_date <= due_date_to)
    if effective_date_from is not None:
        q = q.where(func.coalesce(Invoice.effective_date, Invoice.invoice_date) >= effective_date_from)
    if effective_date_to is not None:
        q = q.where(func.coalesce(Invoice.effective_date, Invoice.invoice_date) <= effective_date_to)
    if posted_date_from is not None:
        q = q.where(Invoice.posted_at >= posted_date_from)
    if posted_date_to is not None:
        q = q.where(Invoice.posted_at <= posted_date_to)
    result = await db.execute(q)
    rows = result.unique().scalars().all()
    if not rows:
        return []
    inv_ids = [r.id for r in rows]
    pay_result = await db.execute(
        select(payment_invoices.c.invoice_id, payment_invoices.c.payment_id, Payment.payment_date)
        .select_from(payment_invoices)
        .join(Payment, Payment.id == payment_invoices.c.payment_id)
        .where(payment_invoices.c.invoice_id.in_(inv_ids))
    )
    payment_map = {r.invoice_id: (r.payment_id, str(r.payment_date)) for r in pay_result.all()}
    out = []
    for r in rows:
        data = InvoiceResponse.model_validate(r).model_dump()
        pid, pdate = payment_map.get(r.id, (None, None))
        data["payment_id"] = pid
        data["payment_date"] = pdate
        out.append(InvoiceResponse(**data))
    return out


@router.post("", response_model=InvoiceResponse)
async def invoice_create(
    body: InvoiceCreate,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_ap_manage),
):
    inv = Invoice(
        project_id=project_id,
        vendor_id=body.vendor_id,
        purchase_order_id=body.purchase_order_id,
        invoice_number=body.invoice_number,
        invoice_date=body.invoice_date,
        due_date=body.due_date,
        effective_date=body.effective_date,
        amount=body.amount,
        tax_incentive_code=body.tax_incentive_code,
        flag_1099=body.flag_1099,
        description=body.description,
        status="draft",
    )
    db.add(inv)
    await db.flush()
    for i, line in enumerate(body.lines):
        db.add(InvoiceLine(
            invoice_id=inv.id,
            account_id=line.account_id,
            amount=line.amount,
            line_description=line.line_description,
            tax_incentive_code=line.tax_incentive_code,
            box_1099=line.box_1099,
            sort_order=i,
            purchase_order_line_id=line.purchase_order_line_id,
        ))
    await db.flush()
    await db.refresh(inv)
    await db.refresh(inv, ["lines"])
    return InvoiceResponse.model_validate(inv)


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def invoice_get(
    invoice_id: int,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    result = await db.execute(
        select(Invoice).where(Invoice.id == invoice_id, Invoice.project_id == project_id).options(selectinload(Invoice.lines))
    )
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return InvoiceResponse.model_validate(obj)


@router.patch("/{invoice_id}", response_model=InvoiceResponse)
async def invoice_update(
    invoice_id: int,
    body: InvoiceUpdate,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_ap_manage),
):
    result = await db.execute(
        select(Invoice)
        .where(Invoice.id == invoice_id, Invoice.project_id == project_id)
        .options(selectinload(Invoice.lines), selectinload(Invoice.ledger_transaction))
    )
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Invoice not found")
    data = body.model_dump(exclude_unset=True)
    lines_data = data.pop("lines", None)
    is_urgent_only = set(data.keys()) <= {"is_urgent"} and lines_data is None
    if not is_urgent_only and obj.status != "draft":
        raise HTTPException(status_code=403, detail="Only draft invoices can be updated (except is_urgent)")
    for k, v in data.items():
        setattr(obj, k, v)
    if lines_data is not None:
        await db.execute(delete(InvoiceLine).where(InvoiceLine.invoice_id == obj.id))
        for i, line in enumerate(lines_data):
            db.add(InvoiceLine(
                invoice_id=obj.id,
                account_id=line["account_id"],
                amount=line["amount"],
                line_description=line.get("line_description"),
                tax_incentive_code=line.get("tax_incentive_code"),
                box_1099=line.get("box_1099"),
                sort_order=i,
                purchase_order_line_id=line.get("purchase_order_line_id"),
            ))
    await db.flush()
    await db.refresh(obj)
    await db.refresh(obj, ["lines"])
    return InvoiceResponse.model_validate(obj)


@router.post("/{invoice_id}/post")
async def invoice_post(
    invoice_id: int,
    body: InvoicePostBody,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """
    Post invoice to ledger: debit expense(s) from distribution lines, credit AP.
    If distribution lines exist, one debit per line to its account; else single debit to expense_account_id.
    """
    period_id = body.period_id
    expense_account_id = body.expense_account_id
    ap_account_id = body.ap_account_id
    result = await db.execute(select(Invoice).where(Invoice.id == invoice_id, Invoice.project_id == project_id).options(selectinload(Invoice.lines)))
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if inv.status != "draft":
        raise HTTPException(status_code=400, detail="Invoice already posted")
    await assert_period_editable(db, period_id, project_id)

    # If invoice is linked to a PO, validate and prepare relief amounts per PO line
    relief_deltas: dict[int, Decimal] = {}  # po_line_id -> amount to add to amount_relieved
    if inv.purchase_order_id:
        po_result = await db.execute(
            select(PurchaseOrder)
            .where(
                PurchaseOrder.id == inv.purchase_order_id,
                PurchaseOrder.project_id == project_id,
            )
            .options(selectinload(PurchaseOrder.lines))
        )
        po = po_result.scalar_one_or_none()
        if not po:
            raise HTTPException(status_code=400, detail="Purchase order not found or wrong project")
        for inv_line in inv.lines:
            if inv_line.purchase_order_line_id is None:
                continue
            # Resolve PO line and ensure it belongs to this PO
            pol = next((l for l in po.lines if l.id == inv_line.purchase_order_line_id), None)
            if not pol:
                raise HTTPException(
                    status_code=400,
                    detail=f"PO line {inv_line.purchase_order_line_id} not found on this PO",
                )
            remaining = pol.amount - pol.amount_relieved
            if inv_line.amount > remaining:
                raise HTTPException(
                    status_code=400,
                    detail=f"PO line {pol.id} remaining {remaining} is less than invoice line amount {inv_line.amount}",
                )
            relief_deltas[pol.id] = relief_deltas.get(pol.id, Decimal("0")) + inv_line.amount

    if inv.lines:
        entries = []
        for line in inv.lines:
            entries.append({
                "account_id": line.account_id,
                "debit": line.amount,
                "credit": Decimal("0"),
                "line_description": line.line_description or inv.invoice_number,
                "tax_incentive_code": line.tax_incentive_code,
                "box_1099": line.box_1099,
            })
        entries.append({
            "account_id": ap_account_id,
            "debit": Decimal("0"),
            "credit": inv.amount,
            "line_description": inv.invoice_number,
            "tax_incentive_code": None,
            "box_1099": None,
        })
    else:
        tax_code = inv.tax_incentive_code
        box_1099 = 1 if inv.flag_1099 else None
        entries = [
            {"account_id": expense_account_id, "debit": inv.amount, "credit": Decimal("0"), "line_description": inv.invoice_number, "tax_incentive_code": tax_code, "box_1099": box_1099},
            {"account_id": ap_account_id, "debit": Decimal("0"), "credit": inv.amount, "line_description": inv.invoice_number, "tax_incentive_code": tax_code, "box_1099": box_1099},
        ]
    txn = await create_ledger_transaction(
        session=db,
        project_id=project_id,
        period_id=period_id,
        source_type=LedgerSourceType.INVOICE,
        source_id=inv.id,
        description=f"Invoice {inv.invoice_number}",
        transaction_date=inv.invoice_date,
        entries=entries,
    )
    inv.ledger_transaction_id = txn.id
    inv.status = "posted"
    inv.posted_at = datetime.now(timezone.utc)
    inv.effective_date = inv.effective_date or inv.invoice_date
    # Apply relief to PO lines
    for po_line_id, delta in relief_deltas.items():
        pol_result = await db.execute(select(PurchaseOrderLine).where(PurchaseOrderLine.id == po_line_id))
        pol = pol_result.scalar_one_or_none()
        if pol:
            pol.amount_relieved = pol.amount_relieved + delta
    await db.flush()
    await db.refresh(inv)
    await db.refresh(inv, ["lines", "ledger_transaction"])
    return {"ledger_transaction_id": txn.id, "transaction_number": txn.transaction_number, "invoice": InvoiceResponse.model_validate(inv)}


@router.post("/{invoice_id}/reverse")
async def invoice_reverse(
    invoice_id: int,
    body: InvoiceReverseBody,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_ap_manage),
):
    """Reverse a posted invoice by creating an offsetting ledger transaction and marking the invoice reversed."""
    result = await db.execute(
        select(Invoice)
        .where(Invoice.id == invoice_id, Invoice.project_id == project_id)
        .options(selectinload(Invoice.lines))
    )
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if inv.status != "posted":
        raise HTTPException(status_code=400, detail="Only posted invoices can be reversed")
    if not inv.ledger_transaction_id:
        raise HTTPException(status_code=400, detail="Invoice has no ledger transaction")
    await assert_period_editable(db, body.period_id, project_id)
    txn_result = await db.execute(
        select(LedgerTransaction)
        .where(LedgerTransaction.id == inv.ledger_transaction_id)
        .options(selectinload(LedgerTransaction.entries))
    )
    orig_txn = txn_result.scalar_one_or_none()
    if not orig_txn or not orig_txn.entries:
        raise HTTPException(status_code=400, detail="Original transaction or entries not found")
    # Build offsetting entries: swap debit and credit
    reversal_entries = [
        {
            "account_id": e.account_id,
            "debit": e.credit,
            "credit": e.debit,
            "line_description": e.line_description,
            "tax_incentive_code": e.tax_incentive_code,
            "box_1099": e.box_1099,
        }
        for e in orig_txn.entries
    ]
    rev_txn = await create_ledger_transaction(
        session=db,
        project_id=project_id,
        period_id=body.period_id,
        source_type=LedgerSourceType.INVOICE_REVERSAL,
        source_id=inv.id,
        description=f"Reversal of Invoice {inv.invoice_number}",
        transaction_date=inv.effective_date or inv.invoice_date,
        entries=reversal_entries,
    )
    inv.status = "reversed"
    # Reverse PO line relief: subtract this invoice's line amounts from amount_relieved
    for inv_line in inv.lines:
        if inv_line.purchase_order_line_id is not None:
            pol_result = await db.execute(
                select(PurchaseOrderLine).where(PurchaseOrderLine.id == inv_line.purchase_order_line_id)
            )
            pol = pol_result.scalar_one_or_none()
            if pol:
                pol.amount_relieved = max(Decimal("0"), pol.amount_relieved - inv_line.amount)
    await db.flush()
    await db.refresh(inv)
    await db.refresh(inv, ["lines", "ledger_transaction"])
    return {
        "reversal_transaction_id": rev_txn.id,
        "reversal_transaction_number": rev_txn.transaction_number,
        "invoice": InvoiceResponse.model_validate(inv),
    }
