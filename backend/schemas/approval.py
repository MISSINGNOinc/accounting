"""Schemas for approval workflows and actions."""
from pydantic import BaseModel


class ApprovalStepCreate(BaseModel):
    step_order: int
    approver_user_id: int


class ApprovalStepResponse(BaseModel):
    id: int
    workflow_id: int
    step_order: int
    approver_user_id: int

    class Config:
        from_attributes = True


class ApprovalWorkflowCreate(BaseModel):
    workflow_type: str  # purchase_order | vendor_payment
    name: str
    enabled: bool = True
    steps: list[ApprovalStepCreate] = []


class ApprovalWorkflowResponse(BaseModel):
    id: int
    project_id: int
    workflow_type: str
    name: str
    enabled: bool
    steps: list[ApprovalStepResponse] = []

    class Config:
        from_attributes = True


class SubmitForApprovalBody(BaseModel):
    workflow_id: int


class ApprovalActionBody(BaseModel):
    action: str  # approved | denied
