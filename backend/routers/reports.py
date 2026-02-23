"""
Accounting reports: general ledger with filters and CSV export.
"""
import csv
import io
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import get_project_id_checked
from backend.database import get_db
from backend.models.base import LedgerEntry, LedgerTransaction, ChartOfAccounts
from backend.models.invoice import Invoice
from backend.models.vendor import Vendor

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/general-ledger")
async def general_ledger(
    period_id: int = Query(...),
    transaction_date_from: str | None = Query(None),
    transaction_date_to: str | None = Query(None),
    source_type: str | None = Query(None, description="Transaction type: invoice, journal, etc."),
    vendor_id: int | None = Query(None),
    account_id: int | None = Query(None),
    format: str | None = Query(None, alias="format"),
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """
    General ledger report: transaction-level lines for the given period.
    Optional filters: date range, source type, vendor (for invoice transactions), account.
    """
    q = (
        select(
            LedgerTransaction.transaction_number,
            LedgerTransaction.transaction_date,
            LedgerTransaction.source_type,
            LedgerTransaction.description,
            LedgerEntry.account_id,
            ChartOfAccounts.code.label("account_code"),
            ChartOfAccounts.name.label("account_name"),
            LedgerEntry.debit,
            LedgerEntry.credit,
            LedgerEntry.line_description,
            LedgerEntry.tax_incentive_code,
            LedgerEntry.box_1099,
            Vendor.name.label("vendor_name"),
        )
        .select_from(LedgerEntry)
        .join(LedgerTransaction, LedgerEntry.transaction_id == LedgerTransaction.id)
        .join(ChartOfAccounts, LedgerEntry.account_id == ChartOfAccounts.id)
        .outerjoin(
            Invoice,
            (LedgerTransaction.source_id == Invoice.id)
            & (LedgerTransaction.source_type == "invoice"),
        )
        .outerjoin(Vendor, Invoice.vendor_id == Vendor.id)
        .where(LedgerTransaction.project_id == project_id)
        .where(LedgerTransaction.period_id == period_id)
        .order_by(LedgerTransaction.transaction_number, LedgerEntry.id)
    )
    if transaction_date_from is not None:
        q = q.where(LedgerTransaction.transaction_date >= transaction_date_from)
    if transaction_date_to is not None:
        q = q.where(LedgerTransaction.transaction_date <= transaction_date_to)
    if source_type is not None:
        q = q.where(LedgerTransaction.source_type == source_type)
    if vendor_id is not None:
        q = q.where(Invoice.vendor_id == vendor_id)
    if account_id is not None:
        q = q.where(LedgerEntry.account_id == account_id)

    result = await db.execute(q)
    rows = result.all()

    data = [
        {
            "transaction_number": r.transaction_number,
            "transaction_date": str(r.transaction_date),
            "source_type": r.source_type.value if hasattr(r.source_type, "value") else str(r.source_type),
            "description": r.description,
            "vendor_name": r.vendor_name,
            "account_id": r.account_id,
            "account_code": r.account_code,
            "account_name": r.account_name,
            "debit": str(r.debit),
            "credit": str(r.credit),
            "line_description": r.line_description,
            "tax_incentive_code": r.tax_incentive_code,
            "box_1099": r.box_1099,
        }
        for r in rows
    ]

    if format == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=[
                "transaction_number",
                "transaction_date",
                "source_type",
                "description",
                "vendor_name",
                "account_code",
                "account_name",
                "debit",
                "credit",
                "line_description",
                "tax_incentive_code",
                "box_1099",
            ],
        )
        writer.writeheader()
        for row in data:
            writer.writerow({k: row.get(k, "") for k in writer.fieldnames})
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=general-ledger.csv"},
        )
    return data
