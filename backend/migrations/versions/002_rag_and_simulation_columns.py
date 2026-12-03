"""Add simulation isolation flags and RAG knowledge tables.

Revision ID: 002_rag_and_simulation_columns
Revises: 001_initial_schema
Create Date: 2026-12-03
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "002_rag_and_simulation_columns"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "grievances" in existing_tables:
        grievance_cols = {col["name"] for col in inspector.get_columns("grievances")}
        with op.batch_alter_table("grievances") as batch_op:
            if "is_simulated" not in grievance_cols:
                batch_op.add_column(
                    sa.Column("is_simulated", sa.Boolean(), nullable=False, server_default=sa.text("0"))
                )
            if "simulation_run_id" not in grievance_cols:
                batch_op.add_column(sa.Column("simulation_run_id", sa.String(length=64), nullable=True))

    if "knowledge_documents" not in existing_tables:
        op.create_table(
            "knowledge_documents",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("document_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("document_name", sa.String(length=255), nullable=False),
            sa.Column("document_type", sa.String(length=64), nullable=False),
            sa.Column("department", sa.String(length=120), nullable=False),
            sa.Column("source", sa.String(length=255), nullable=False),
            sa.Column("version", sa.String(length=32), nullable=False),
            sa.Column("file_hash", sa.String(length=64), nullable=False),
            sa.Column("file_size_bytes", sa.Integer(), nullable=False),
            sa.Column("page_count", sa.Integer(), nullable=False),
            sa.Column("chunk_count", sa.Integer(), nullable=False),
            sa.Column("ingestion_status", sa.String(length=32), nullable=False),
            sa.Column("verification_status", sa.String(length=32), nullable=False),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("uploaded_by", sa.String(length=150), nullable=True),
            sa.Column("ingestion_timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if "knowledge_chunks" not in existing_tables:
        op.create_table(
            "knowledge_chunks",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("chunk_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column(
                "document_pk",
                sa.Integer(),
                sa.ForeignKey("knowledge_documents.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("document_id", sa.String(length=64), nullable=False),
            sa.Column("faiss_id", sa.Integer(), nullable=True),
            sa.Column("chunk_index", sa.Integer(), nullable=False),
            sa.Column("page_number", sa.Integer(), nullable=True),
            sa.Column("section_title", sa.String(length=255), nullable=True),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("token_count", sa.Integer(), nullable=False),
            sa.Column("metadata_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if "knowledge_chunks" in existing_tables:
        op.drop_table("knowledge_chunks")
    if "knowledge_documents" in existing_tables:
        op.drop_table("knowledge_documents")
    if "grievances" in existing_tables:
        grievance_cols = {col["name"] for col in inspector.get_columns("grievances")}
        with op.batch_alter_table("grievances") as batch_op:
            if "simulation_run_id" in grievance_cols:
                batch_op.drop_column("simulation_run_id")
            if "is_simulated" in grievance_cols:
                batch_op.drop_column("is_simulated")
