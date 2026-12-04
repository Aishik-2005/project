"""Add otp_verifications table for Citizen Portal OTP security.

Revision ID: 003_otp_verifications
Revises: 002_rag_and_simulation_columns
Create Date: 2026-12-04
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "003_otp_verifications"
down_revision = "002_rag_and_simulation_columns"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    if "otp_verifications" not in set(inspector.get_table_names()):
        op.create_table(
            "otp_verifications",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("full_name", sa.String(length=150), nullable=False),
            sa.Column("email", sa.String(length=150), nullable=False),
            sa.Column("mobile", sa.String(length=20), nullable=False),
            sa.Column("channel", sa.String(length=16), nullable=False),
            sa.Column("target_contact", sa.String(length=150), nullable=False),
            sa.Column("otp_hash", sa.String(length=128), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("resend_available_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_used", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("client_ip", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_otp_lookup", "otp_verifications", ["session_id", "mobile", "is_used"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    if "otp_verifications" in set(inspector.get_table_names()):
        op.drop_index("ix_otp_lookup", table_name="otp_verifications")
        op.drop_table("otp_verifications")
