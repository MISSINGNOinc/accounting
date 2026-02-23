"""
Approval workflows: CRUD for workflows and steps; submit PO for approval; approve/deny.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.auth import get_project_id_checked, get_current_user, require_ap_manage, require_accountant
from backend.database import get_db
from backend.models.approval import ApprovalWorkflow, ApprovalStep, ApprovalAction, ApprovalWorkflowType
from backend.models.purchase_order import PurchaseOrder
from backend.models.user import User
from backend.schemas.approval import (
    ApprovalWorkflowCreate,
    ApprovalWorkflowResponse,
    ApprovalStepResponse,
    SubmitForApprovalBody,
    ApprovalActionBody,
)

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("/workflows", response_model=list[ApprovalWorkflowResponse])
async def list_workflows(
    workflow_type: str | None = None,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
):
    """List approval workflows for the project, optionally filtered by type."""
    q = (
        select(ApprovalWorkflow)
        .where(ApprovalWorkflow.project_id == project_id)
        .options(selectinload(ApprovalWorkflow.steps))
    )
    if workflow_type:
        q = q.where(ApprovalWorkflow.workflow_type == workflow_type)
    result = await db.execute(q)
    workflows = result.scalars().unique().all()
    out = []
    for w in workflows:
        data = ApprovalWorkflowResponse(
            id=w.id,
            project_id=w.project_id,
            workflow_type=w.workflow_type.value,
            name=w.name,
            enabled=w.enabled,
            steps=[ApprovalStepResponse.model_validate(s) for s in w.steps],
        )
        out.append(data)
    return out


@router.post("/workflows", response_model=ApprovalWorkflowResponse)
async def create_workflow(
    body: ApprovalWorkflowCreate,
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(require_accountant),
):
    """Create an approval workflow with steps."""
    w = ApprovalWorkflow(
        project_id=project_id,
        workflow_type=ApprovalWorkflowType(body.workflow_type),
        name=body.name,
        enabled=body.enabled,
    )
    db.add(w)
    await db.flush()
    for s in body.steps:
        db.add(ApprovalStep(
            workflow_id=w.id,
            step_order=s.step_order,
            approver_user_id=s.approver_user_id,
        ))
    await db.flush()
    await db.refresh(w, ["steps"])
    await db.commit()
    return ApprovalWorkflowResponse(
        id=w.id,
        project_id=w.project_id,
        workflow_type=w.workflow_type.value,
        name=w.name,
        enabled=w.enabled,
        steps=[ApprovalStepResponse.model_validate(s) for s in w.steps],
    )


@router.get("/pending")
async def list_pending(
    db: AsyncSession = Depends(get_db),
    project_id: int = Depends(get_project_id_checked),
    current_user: User = Depends(get_current_user),
):
    """List POs (and later payment batches) pending the current user's approval."""
    # Find POs in pending_approval for this project that are at a step where current_user is the approver
    po_result = await db.execute(
        select(PurchaseOrder)
        .where(
            PurchaseOrder.project_id == project_id,
            PurchaseOrder.approval_status == "pending_approval",
        )
    )
    pos = po_result.scalars().all()
    pending = []
    for po in pos:
        if not po.approval_workflow_id:
            continue
        w_result = await db.execute(
            select(ApprovalWorkflow)
            .where(ApprovalWorkflow.id == po.approval_workflow_id)
            .options(selectinload(ApprovalWorkflow.steps))
        )
        w = w_result.scalar_one_or_none()
        if not w or not w.steps:
            continue
        step_index = po.current_approval_step
        if step_index >= len(w.steps):
            continue
        step = w.steps[step_index]
        if step.approver_user_id == current_user.id:
            pending.append({
                "document_type": "purchase_order",
                "document_id": po.id,
                "po_number": po.po_number,
                "amount": str(po.amount),
                "workflow_name": w.name,
                "step_index": step_index,
            })
    return {"pending": pending}


@router.post("/purchase-orders/{po_id}/submit")
async def submit_po_for_approval(
  po_id: int,
  body: SubmitForApprovalBody,
  db: AsyncSession = Depends(get_db),
  project_id: int = Depends(get_project_id_checked),
):
    """Submit a draft PO for approval using the given workflow."""
    result = await db.execute(
        select(PurchaseOrder).where(
            PurchaseOrder.id == po_id,
            PurchaseOrder.project_id == project_id,
        )
    )
    po = result.scalar_one_or_none()
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    if po.status != "draft":
        raise HTTPException(status_code=400, detail="Only draft POs can be submitted for approval")
    w_result = await db.execute(
        select(ApprovalWorkflow).where(
            ApprovalWorkflow.id == body.workflow_id,
            ApprovalWorkflow.project_id == project_id,
        )
    )
    w = w_result.scalar_one_or_none()
    if not w:
        raise HTTPException(status_code=404, detail="Workflow not found")
    if w.workflow_type != ApprovalWorkflowType.PURCHASE_ORDER:
        raise HTTPException(status_code=400, detail="Workflow is not for purchase orders")
    po.approval_status = "pending_approval"
    po.current_approval_step = 0
    po.approval_workflow_id = w.id
    await db.commit()
    return {"approval_status": "pending_approval", "workflow_id": w.id}


@router.post("/purchase-orders/{po_id}/approve")
async def approve_or_deny_po(
  po_id: int,
  body: ApprovalActionBody,
  db: AsyncSession = Depends(get_db),
  project_id: int = Depends(require_ap_manage),
  current_user: User = Depends(get_current_user),
):
    """Approve or deny a PO at the current step (only if current user is the step approver)."""
    if body.action not in ("approved", "denied"):
        raise HTTPException(status_code=400, detail="action must be approved or denied")
    result = await db.execute(
        select(PurchaseOrder).where(
            PurchaseOrder.id == po_id,
            PurchaseOrder.project_id == project_id,
        )
    )
    po = result.scalar_one_or_none()
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    if po.approval_status != "pending_approval":
        raise HTTPException(status_code=400, detail="PO is not pending approval")
    w_result = await db.execute(
        select(ApprovalWorkflow)
        .where(ApprovalWorkflow.id == po.approval_workflow_id)
        .options(selectinload(ApprovalWorkflow.steps))
    )
    w = w_result.scalar_one_or_none()
    if not w or not w.steps:
        raise HTTPException(status_code=400, detail="Workflow or steps not found")
    step_index = po.current_approval_step
    if step_index >= len(w.steps):
        raise HTTPException(status_code=400, detail="Invalid step")
    step = w.steps[step_index]
    if step.approver_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You are not the approver for this step")
    db.add(ApprovalAction(
        workflow_id=w.id,
        document_type="purchase_order",
        document_id=po.id,
        step_index=step_index,
        approver_user_id=current_user.id,
        action=body.action,
    ))
    if body.action == "denied":
        po.approval_status = "denied"
        await db.commit()
        return {"approval_status": "denied"}
    if step_index + 1 >= len(w.steps):
        po.approval_status = "approved"
        await db.commit()
        return {"approval_status": "approved"}
    po.current_approval_step = step_index + 1
    await db.commit()
    return {"approval_status": "pending_approval", "current_approval_step": step_index + 1}
