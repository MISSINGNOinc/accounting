from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.database import get_db
from backend.models.base import LedgerSourceType
from backend.models.purchase_order import PurchaseOrder, PurchaseOrderLine
from backend.schemas.purchase_order import PurchaseOrderCreate, PurchaseOrderResponse
from backend.auth import get_project_id_checked, require_ap_manage
from backend.services.ledger import create_ledger_transaction
from backend.services.period import assert_period_editable

router = APIRouter(prefix="/purchase-orders", tags=["purchase-orders"])


@router.get("", response_model=list[PurchaseOrderResponse])
async def po_list(
    vendor_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    q = select(PurchaseOrder).where(PurchaseOrder.project_id == project_id).order_by(PurchaseOrder.created_at.desc()).options(selectinload(PurchaseOrder.lines))
    if vendor_id is not None:
        q = q.where(PurchaseOrder.vendor_id == vendor_id)
    result = await db.execute(q)
    return [PurchaseOrderResponse.model_validate(r) for r in result.scalars().all()]


@router.post("", response_model=PurchaseOrderResponse)
async def po_create(
    body: PurchaseOrderCreate,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_ap_manage),
):
    obj = PurchaseOrder(
        project_id=project_id,
        vendor_id=body.vendor_id,
        po_number=body.po_number,
        order_date=body.order_date,
        amount=body.amount,
        tax_incentive_code=body.tax_incentive_code,
        flag_1099=body.flag_1099,
        description=body.description,
        status="draft",
    )
    db.add(obj)
    await db.flush()
    for i, line in enumerate(body.lines):
        db.add(PurchaseOrderLine(
            purchase_order_id=obj.id,
            account_id=line.account_id,
            amount=line.amount,
            line_description=line.line_description,
            tax_incentive_code=line.tax_incentive_code,
            box_1099=line.box_1099,
            sort_order=i,
        ))
    await db.flush()
    await db.refresh(obj)
    await db.refresh(obj, ["lines"])
    return PurchaseOrderResponse.model_validate(obj)


@router.get("/{po_id}", response_model=PurchaseOrderResponse)
async def po_get(
    po_id: int,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    result = await db.execute(
        select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.project_id == project_id).options(selectinload(PurchaseOrder.lines))
    )
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    return PurchaseOrderResponse.model_validate(obj)


@router.post("/{po_id}/post")
async def po_post(
    po_id: int,
    period_id: int,
    expense_account_id: int,
    ap_account_id: int,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_ap_manage),
):
    """Post PO to ledger: debit expense(s) from distribution lines, credit AP. If no lines, single debit to expense_account_id."""
    result = await db.execute(
        select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.project_id == project_id).options(selectinload(PurchaseOrder.lines))
    )
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    if obj.status != "draft":
        raise HTTPException(status_code=400, detail="Already posted")
    if obj.approval_workflow_id is not None and obj.approval_status != "approved":
        raise HTTPException(
            status_code=400,
            detail="PO must be fully approved before posting (or submit for approval first)",
        )
    await assert_period_editable(db, period_id, project_id)
    if obj.lines:
        entries = []
        for line in obj.lines:
            entries.append({
                "account_id": line.account_id,
                "debit": line.amount,
                "credit": Decimal("0"),
                "line_description": line.line_description or obj.po_number,
                "tax_incentive_code": line.tax_incentive_code,
                "box_1099": line.box_1099,
            })
        entries.append({
            "account_id": ap_account_id,
            "debit": Decimal("0"),
            "credit": obj.amount,
            "line_description": obj.po_number,
            "tax_incentive_code": None,
            "box_1099": None,
        })
    else:
        tax_code = obj.tax_incentive_code
        box_1099 = 1 if obj.flag_1099 else None
        entries = [
            {"account_id": expense_account_id, "debit": obj.amount, "credit": Decimal("0"), "line_description": obj.po_number, "tax_incentive_code": tax_code, "box_1099": box_1099},
            {"account_id": ap_account_id, "debit": Decimal("0"), "credit": obj.amount, "line_description": obj.po_number, "tax_incentive_code": tax_code, "box_1099": box_1099},
        ]
    txn = await create_ledger_transaction(
        session=db,
        project_id=project_id,
        period_id=period_id,
        source_type=LedgerSourceType.PURCHASE_ORDER,
        source_id=obj.id,
        description=f"PO {obj.po_number}",
        transaction_date=obj.order_date,
        entries=entries,
    )
    obj.ledger_transaction_id = txn.id
    obj.status = "posted"
    await db.flush()
    await db.refresh(obj)
    return {"ledger_transaction_id": txn.id, "transaction_number": txn.transaction_number}
