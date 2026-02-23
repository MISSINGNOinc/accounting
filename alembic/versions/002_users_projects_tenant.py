"""Add users, projects, and project_id to all tenant tables.

Revision ID: 002
Revises: 001
Create Date: 2025-02-20

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Projects (must exist before FKs)
    op.create_table(
        "projects",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_projects_slug", "projects", ["slug"], unique=True)

    # Users
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=True),
        sa.Column("role", sa.Enum("member", "administrator", name="userrole"), nullable=False, server_default="member"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )

    # Insert default project so existing data can reference it
    op.execute("INSERT INTO projects (id, name, slug) VALUES (1, 'Default', 'default')")

    # Add project_id to accounting_periods
    op.add_column("accounting_periods", sa.Column("project_id", sa.Integer(), nullable=True))
    op.execute("UPDATE accounting_periods SET project_id = 1")
    op.alter_column("accounting_periods", "project_id", nullable=False)
    op.create_foreign_key("fk_periods_project", "accounting_periods", "projects", ["project_id"], ["id"], ondelete="CASCADE")
    op.drop_constraint("accounting_periods_name_key", "accounting_periods", type_="unique")
    op.create_unique_constraint("uq_periods_project_name", "accounting_periods", ["project_id", "name"])

    # Add project_id to chart_of_accounts
    op.add_column("chart_of_accounts", sa.Column("project_id", sa.Integer(), nullable=True))
    op.execute("UPDATE chart_of_accounts SET project_id = 1")
    op.alter_column("chart_of_accounts", "project_id", nullable=False)
    op.create_foreign_key("fk_coa_project", "chart_of_accounts", "projects", ["project_id"], ["id"], ondelete="CASCADE")
    op.drop_constraint("chart_of_accounts_code_key", "chart_of_accounts", type_="unique")
    op.create_unique_constraint("uq_coa_project_code", "chart_of_accounts", ["project_id", "code"])

    # Add project_id to ledger_transactions
    op.add_column("ledger_transactions", sa.Column("project_id", sa.Integer(), nullable=True))
    op.execute("UPDATE ledger_transactions SET project_id = 1")
    op.alter_column("ledger_transactions", "project_id", nullable=False)
    op.create_foreign_key("fk_ledger_txn_project", "ledger_transactions", "projects", ["project_id"], ["id"], ondelete="CASCADE")
    op.drop_constraint("ledger_transactions_transaction_number_key", "ledger_transactions", type_="unique")
    op.create_unique_constraint("uq_ledger_txn_project_number", "ledger_transactions", ["project_id", "transaction_number"])

    # Vendors, banks, employees, invoices, petty_cash, pcard_transactions, purchase_orders, journal_entries, bank_reconciliations
    for table in ("vendors", "bank_accounts", "employees", "invoices", "petty_cash", "pcard_transactions", "purchase_orders", "journal_entries", "bank_reconciliations"):
        op.add_column(table, sa.Column("project_id", sa.Integer(), nullable=True))
        op.execute(f"UPDATE {table} SET project_id = 1")
        op.alter_column(table, "project_id", nullable=False)
        op.create_foreign_key(f"fk_{table}_project", table, "projects", ["project_id"], ["id"], ondelete="CASCADE")

    op.drop_constraint("employees_employee_id_key", "employees", type_="unique")
    op.create_unique_constraint("uq_employees_project_employee_id", "employees", ["project_id", "employee_id"])
    op.drop_constraint("purchase_orders_po_number_key", "purchase_orders", type_="unique")
    op.create_unique_constraint("uq_po_project_po_number", "purchase_orders", ["project_id", "po_number"])

    # Initial admin user (email: admin@example.com, password: admin123)
    import bcrypt
    from sqlalchemy import text
    pwd_hash = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode("utf-8")
    conn = op.get_bind()
    conn.execute(text(
        "INSERT INTO users (email, password_hash, full_name, role, active) "
        "VALUES ('admin@example.com', :pwd, 'Administrator', 'administrator', true)"
    ), {"pwd": pwd_hash})


def downgrade() -> None:
    op.drop_constraint("uq_po_project_po_number", "purchase_orders", type_="unique")
    op.create_unique_constraint("purchase_orders_po_number_key", "purchase_orders", ["po_number"])
    op.drop_constraint("uq_employees_project_employee_id", "employees", type_="unique")
    op.create_unique_constraint("employees_employee_id_key", "employees", ["employee_id"])

    for table in ("bank_reconciliations", "journal_entries", "purchase_orders", "pcard_transactions", "petty_cash", "invoices", "employees", "bank_accounts", "vendors"):
        op.drop_constraint(f"fk_{table}_project", table, type_="foreignkey")
        op.drop_column(table, "project_id")

    op.drop_constraint("uq_ledger_txn_project_number", "ledger_transactions", type_="unique")
    op.create_unique_constraint("ledger_transactions_transaction_number_key", "ledger_transactions", ["transaction_number"])
    op.drop_constraint("fk_ledger_txn_project", "ledger_transactions", type_="foreignkey")
    op.drop_column("ledger_transactions", "project_id")

    op.drop_constraint("uq_coa_project_code", "chart_of_accounts", type_="unique")
    op.create_unique_constraint("chart_of_accounts_code_key", "chart_of_accounts", ["code"])
    op.drop_constraint("fk_coa_project", "chart_of_accounts", type_="foreignkey")
    op.drop_column("chart_of_accounts", "project_id")

    op.drop_constraint("uq_periods_project_name", "accounting_periods", type_="unique")
    op.create_unique_constraint("accounting_periods_name_key", "accounting_periods", ["name"])
    op.drop_constraint("fk_periods_project", "accounting_periods", type_="foreignkey")
    op.drop_column("accounting_periods", "project_id")

    op.drop_table("users")
    op.drop_index("ix_projects_slug", "projects")
    op.drop_table("projects")
    op.execute("DROP TYPE userrole")
