"""
Budget lines and EFC (Estimated Final Cost) report.
Budget = planned amount per account; Actual = ledger to date; Commitment = open POs; EFC = Actual + Commitment.
"""
import csv
import io
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.auth import get_project_id_checked, require_accountant
from backend.database import get_db
from backend.models.base import (
    AccountingPeriod,
    ChartOfAccounts,
    LedgerEntry,
    LedgerTransaction,
)
from backend.models.budget import BudgetLine
from backend.models.purchase_order import PurchaseOrder, PurchaseOrderLine
from backend.schemas.budget import (
    BudgetLineResponse,
    BudgetBulkUpsert,
    EfcReportRow,
)

router = APIRouter(prefix="/budget", tags=["budget"])


@router.get("", response_model=list[BudgetLineResponse])
async def list_budget(
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """List all budget lines for the project."""
    result = await db.execute(
        select(BudgetLine).where(BudgetLine.project_id == project_id).order_by(BudgetLine.account_id)
    )
    return [BudgetLineResponse.model_validate(r) for r in result.scalars().all()]


@router.post("/import")
async def budget_import(
    body: BudgetBulkUpsert,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_accountant),
):
    """Create or update budget lines. Each line sets budget for that account; others unchanged."""
    for line in body.lines:
        if line.amount < 0:
            raise HTTPException(status_code=400, detail="Budget amount cannot be negative")
        result = await db.execute(
            select(BudgetLine).where(
                BudgetLine.project_id == project_id,
                BudgetLine.account_id == line.account_id,
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.amount = line.amount
        else:
            db.add(BudgetLine(project_id=project_id, account_id=line.account_id, amount=line.amount))
    await db.commit()
    result = await db.execute(
        select(BudgetLine).where(BudgetLine.project_id == project_id).order_by(BudgetLine.account_id)
    )
    return [BudgetLineResponse.model_validate(r) for r in result.scalars().all()]


@router.get("/efc-report", response_model=list[EfcReportRow])
async def efc_report(
    period_id: int = Query(..., description="Period through which to compute actuals"),
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """
    EFC (Estimated Final Cost) report: Budget, Actual (ledger through period), Commitment (open POs),
    EFC = Actual + Commitment, Variance = Budget - EFC.
    """
    period_result = await db.execute(
        select(AccountingPeriod).where(
            AccountingPeriod.id == period_id,
            AccountingPeriod.project_id == project_id,
        )
    )
    period = period_result.scalar_one_or_none()
    if not period:
        raise HTTPException(status_code=404, detail="Period not found")

    # Actuals: sum (debit - credit) per account for all transactions in periods with end_date <= period.end_date
    subq_periods = (
        select(AccountingPeriod.id).where(
            AccountingPeriod.project_id == project_id,
            AccountingPeriod.end_date <= period.end_date,
        )
    )
    actuals_q = (
        select(
            LedgerEntry.account_id,
            (func.coalesce(func.sum(LedgerEntry.debit), 0) - func.coalesce(func.sum(LedgerEntry.credit), 0)).label("actual"),
        )
        .join(LedgerTransaction, LedgerEntry.transaction_id == LedgerTransaction.id)
        .where(LedgerTransaction.period_id.in_(subq_periods))
        .where(LedgerTransaction.project_id == project_id)
        .group_by(LedgerEntry.account_id)
    )
    actuals_result = await db.execute(actuals_q)
    actuals_map = {r.account_id: Decimal(str(r.actual)) for r in actuals_result.all()}

    # Commitments: open POs (draft or posted), per account: sum (amount - amount_relieved) for each PO line
    commit_q = (
        select(
            PurchaseOrderLine.account_id,
            func.sum(PurchaseOrderLine.amount - PurchaseOrderLine.amount_relieved).label("commitment"),
        )
        .join(PurchaseOrder, PurchaseOrderLine.purchase_order_id == PurchaseOrder.id)
        .where(PurchaseOrder.project_id == project_id)
        .where(PurchaseOrder.status.in_(["draft", "posted"]))
        .group_by(PurchaseOrderLine.account_id)
    )
    commit_result = await db.execute(commit_q)
    commitment_map = {r.account_id: Decimal(str(r.commitment)) for r in commit_result.all()}

    # Budget: budget_lines for project
    budget_result = await db.execute(
        select(BudgetLine.account_id, BudgetLine.amount).where(BudgetLine.project_id == project_id)
    )
    budget_map = {r.account_id: r.amount for r in budget_result.all()}

    # All account IDs that have budget, actual, or commitment
    all_account_ids = set(budget_map.keys()) | set(actuals_map.keys()) | set(commitment_map.keys())
    if not all_account_ids:
        return []

    # Load account details
    coa_result = await db.execute(
        select(ChartOfAccounts.id, ChartOfAccounts.code, ChartOfAccounts.name, ChartOfAccounts.account_type).where(
            ChartOfAccounts.id.in_(all_account_ids),
            ChartOfAccounts.project_id == project_id,
        )
    )
    coa_rows = {r.id: (r.code, r.name, r.account_type) for r in coa_result.all()}

    out = []
    for aid in sorted(all_account_ids):
        info = coa_rows.get(aid)
        if not info:
            continue
        code, name, account_type = info
        budget = budget_map.get(aid) or Decimal("0")
        actual = actuals_map.get(aid) or Decimal("0")
        commitment = commitment_map.get(aid) or Decimal("0")
        efc = actual + commitment
        variance = budget - efc
        out.append(
            EfcReportRow(
                account_id=aid,
                code=code,
                name=name,
                account_type=account_type.value if hasattr(account_type, "value") else str(account_type),
                budget=str(budget),
                actual=str(actual),
                commitment=str(commitment),
                efc=str(efc),
                variance=str(variance),
            )
        )
    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["account_id", "code", "name", "account_type", "budget", "actual", "commitment", "efc", "variance"])
        for row in out:
            writer.writerow([row.account_id, row.code, row.name, row.account_type, row.budget, row.actual, row.commitment, row.efc, row.variance])
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=efc-report.csv"},
        )
    return out
