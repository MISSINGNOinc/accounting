"""
Cost reporting: summarize ledger by account, period, and optionally tax incentive.
Read-only; GAAP-aligned balances.
"""
from decimal import Decimal

import csv
import io

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import get_project_id_checked
from backend.database import get_db
from backend.models.base import LedgerEntry, LedgerTransaction, ChartOfAccounts, AccountType

router = APIRouter(prefix="/cost-report", tags=["cost-report"])


@router.get("/by-account")
async def cost_report_by_account(
    period_id: int = Query(...),
    account_id: int | None = Query(None),
    tax_incentive_code: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """
    Sum of debits and credits per account for the given period.
    Optionally filter by account_id and/or tax_incentive_code.
    """
    q = (
        select(
            LedgerEntry.account_id,
            ChartOfAccounts.code,
            ChartOfAccounts.name,
            ChartOfAccounts.account_type,
            func.coalesce(func.sum(LedgerEntry.debit), 0).label("total_debit"),
            func.coalesce(func.sum(LedgerEntry.credit), 0).label("total_credit"),
        )
        .join(LedgerTransaction, LedgerEntry.transaction_id == LedgerTransaction.id)
        .join(ChartOfAccounts, LedgerEntry.account_id == ChartOfAccounts.id)
        .where(LedgerTransaction.period_id == period_id)
        .where(LedgerTransaction.project_id == project_id)
        .group_by(LedgerEntry.account_id, ChartOfAccounts.code, ChartOfAccounts.name, ChartOfAccounts.account_type)
    )
    if account_id is not None:
        q = q.where(LedgerEntry.account_id == account_id)
    if tax_incentive_code is not None:
        q = q.where(LedgerEntry.tax_incentive_code == tax_incentive_code)
    result = await db.execute(q)
    rows = result.all()
    return [
        {
            "account_id": r.account_id,
            "code": r.code,
            "name": r.name,
            "account_type": r.account_type.value if hasattr(r.account_type, "value") else str(r.account_type),
            "total_debit": str(r.total_debit),
            "total_credit": str(r.total_credit),
            "balance": str(Decimal(str(r.total_debit)) - Decimal(str(r.total_credit))),
        }
        for r in rows
    ]


@router.get("/by-tax-incentive")
async def cost_report_by_tax_incentive(
    period_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """Summarize amounts by tax_incentive_code (per entry line) for the period."""
    q = (
        select(
            LedgerEntry.tax_incentive_code,
            func.sum(LedgerEntry.debit).label("total_debit"),
            func.sum(LedgerEntry.credit).label("total_credit"),
        )
        .join(LedgerTransaction, LedgerEntry.transaction_id == LedgerTransaction.id)
        .where(LedgerTransaction.period_id == period_id)
        .where(LedgerTransaction.project_id == project_id)
        .where(LedgerEntry.tax_incentive_code.isnot(None))
        .group_by(LedgerEntry.tax_incentive_code)
    )
    result = await db.execute(q)
    rows = result.all()
    return [
        {
            "tax_incentive_code": r.tax_incentive_code,
            "total_debit": str(r.total_debit or 0),
            "total_credit": str(r.total_credit or 0),
        }
        for r in rows
    ]


@router.get("/trial-balance")
async def trial_balance(
    period_id: int = Query(...),
    account_id: int | None = Query(None),
    tax_incentive_code: str | None = Query(None),
    format: str | None = Query(None, alias="format"),
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """
    Trial balance for the given period: all accounts with total debits, total credits,
    and ending balance. balance_forward is 0 for single-period report.
    """
    q = (
        select(
            LedgerEntry.account_id,
            ChartOfAccounts.code,
            ChartOfAccounts.name,
            ChartOfAccounts.account_type,
            func.coalesce(func.sum(LedgerEntry.debit), 0).label("total_debit"),
            func.coalesce(func.sum(LedgerEntry.credit), 0).label("total_credit"),
        )
        .join(LedgerTransaction, LedgerEntry.transaction_id == LedgerTransaction.id)
        .join(ChartOfAccounts, LedgerEntry.account_id == ChartOfAccounts.id)
        .where(LedgerTransaction.period_id == period_id)
        .where(LedgerTransaction.project_id == project_id)
        .group_by(LedgerEntry.account_id, ChartOfAccounts.code, ChartOfAccounts.name, ChartOfAccounts.account_type)
    )
    if account_id is not None:
        q = q.where(LedgerEntry.account_id == account_id)
    if tax_incentive_code is not None:
        q = q.where(LedgerEntry.tax_incentive_code == tax_incentive_code)
    result = await db.execute(q)
    rows = result.all()
    data = [
        {
            "account_id": r.account_id,
            "code": r.code,
            "name": r.name,
            "account_type": r.account_type.value if hasattr(r.account_type, "value") else str(r.account_type),
            "balance_forward": "0",
            "total_debit": str(r.total_debit),
            "total_credit": str(r.total_credit),
            "ending_balance": str(Decimal(str(r.total_debit)) - Decimal(str(r.total_credit))),
        }
        for r in rows
    ]
    if format == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=["account_id", "code", "name", "account_type", "balance_forward", "total_debit", "total_credit", "ending_balance"],
        )
        writer.writeheader()
        writer.writerows(data)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=trial-balance.csv"},
        )
    return data
