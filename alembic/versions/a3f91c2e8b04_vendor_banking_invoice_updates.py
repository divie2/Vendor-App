"""vendor banking invoice updates

Revision ID: a3f91c2e8b04
Revises: 800e423d5faf
Create Date: 2026-05-18 00:01:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "a3f91c2e8b04"
down_revision = "800e423d5faf"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── vendors: new onboarding fields ───────────────────────────────────────
    op.add_column("vendors", sa.Column("contact_first_name", sa.String(), nullable=True))
    op.add_column("vendors", sa.Column("contact_last_name", sa.String(), nullable=True))
    op.add_column("vendors", sa.Column("contact_email", sa.String(), nullable=True))
    op.add_column("vendors", sa.Column("tax_id", sa.String(), nullable=True))
    op.add_column("vendors", sa.Column("business_type", sa.String(), nullable=True))
    op.add_column("vendors", sa.Column("business_address", sa.String(), nullable=True))
    op.add_column("vendors", sa.Column("website", sa.String(), nullable=True))
    op.add_column("vendors", sa.Column("industry", sa.String(), nullable=True))
    op.add_column("vendors", sa.Column("job_title", sa.String(), nullable=True))
    op.add_column("vendors", sa.Column("department", sa.String(), nullable=True))

    # drop the legacy single contact_name (replaced by first/last name fields)
    op.drop_column("vendors", "contact_name")

    # ── banking_info: new fields ──────────────────────────────────────────────
    op.add_column("banking_info", sa.Column("country_type", sa.String(), nullable=False, server_default="ACH"))
    op.add_column("banking_info", sa.Column("swift_code", sa.String(), nullable=True))
    op.add_column("banking_info", sa.Column("authorized_test_deposit", sa.Boolean(), nullable=True, server_default="false"))

    # ── invoices: add payment_date + flagged status ───────────────────────────
    op.add_column("invoices", sa.Column("payment_date", sa.DateTime(), nullable=True))

    # extend the invoicestatus enum with 'flagged'
    op.execute("ALTER TYPE invoicestatus ADD VALUE IF NOT EXISTS 'flagged'")


def downgrade() -> None:
    op.drop_column("invoices", "payment_date")
    op.drop_column("banking_info", "authorized_test_deposit")
    op.drop_column("banking_info", "swift_code")
    op.drop_column("banking_info", "country_type")
    op.add_column("vendors", sa.Column("contact_name", sa.String(), nullable=True))
    op.drop_column("vendors", "department")
    op.drop_column("vendors", "job_title")
    op.drop_column("vendors", "industry")
    op.drop_column("vendors", "website")
    op.drop_column("vendors", "business_address")
    op.drop_column("vendors", "business_type")
    op.drop_column("vendors", "tax_id")
    op.drop_column("vendors", "contact_email")
    op.drop_column("vendors", "contact_last_name")
    op.drop_column("vendors", "contact_first_name")
