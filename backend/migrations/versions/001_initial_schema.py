"""001_initial_schema

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-12-01 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Departments
    op.create_table(
        'departments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=50), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('contact_email', sa.String(length=120), nullable=True),
        sa.Column('contact_phone', sa.String(length=30), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    op.create_index(op.f('ix_departments_code'), 'departments', ['code'], unique=True)
    op.create_index(op.f('ix_departments_id'), 'departments', ['id'], unique=False)

    # 2. Wards
    op.create_table(
        'wards',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ward_number', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('zone', sa.String(length=50), nullable=False),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('boundary_geojson', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_wards_id'), 'wards', ['id'], unique=False)
    op.create_index(op.f('ix_wards_ward_number'), 'wards', ['ward_number'], unique=True)

    # 3. Users
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=150), nullable=False),
        sa.Column('designation', sa.String(length=120), nullable=False),
        sa.Column('role', sa.String(length=50), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_superuser', sa.Boolean(), nullable=False),
        sa.Column('department_id', sa.Integer(), nullable=True),
        sa.Column('ward_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['department_id'], ['departments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['ward_id'], ['wards.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)

    # 4. Grievances
    op.create_table(
        'grievances',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('complaint_number', sa.String(length=40), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('category', sa.String(length=100), nullable=False),
        sa.Column('department_id', sa.Integer(), nullable=False),
        sa.Column('ward_id', sa.Integer(), nullable=False),
        sa.Column('location_label', sa.String(length=200), nullable=False),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('official_status', sa.String(length=50), nullable=False),
        sa.Column('priority', sa.String(length=50), nullable=False),
        sa.Column('risk_tier', sa.String(length=20), nullable=False),
        sa.Column('breach_probability', sa.Float(), nullable=False),
        sa.Column('confidence_pct', sa.Float(), nullable=False),
        sa.Column('dynamic_priority_score', sa.Float(), nullable=False),
        sa.Column('sla_window_hours', sa.Integer(), nullable=False),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('assigned_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('sla_deadline', sa.DateTime(timezone=True), nullable=False),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('recommended_action', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['department_id'], ['departments.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['ward_id'], ['wards.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_grievances_category', 'grievances', ['category'], unique=False)
    op.create_index(op.f('ix_grievances_complaint_number'), 'grievances', ['complaint_number'], unique=True)
    op.create_index('ix_grievances_dept_status', 'grievances', ['department_id', 'official_status'], unique=False)
    op.create_index(op.f('ix_grievances_department_id'), 'grievances', ['department_id'], unique=False)
    op.create_index(op.f('ix_grievances_id'), 'grievances', ['id'], unique=False)
    op.create_index('ix_grievances_official_status', 'grievances', ['official_status'], unique=False)
    op.create_index('ix_grievances_priority', 'grievances', ['priority'], unique=False)
    op.create_index('ix_grievances_risk_deadline', 'grievances', ['breach_probability', 'sla_deadline'], unique=False)
    op.create_index('ix_grievances_risk_tier', 'grievances', ['risk_tier'], unique=False)
    op.create_index(op.f('ix_grievances_sla_deadline'), 'grievances', ['sla_deadline'], unique=False)
    op.create_index(op.f('ix_grievances_submitted_at'), 'grievances', ['submitted_at'], unique=False)
    op.create_index('ix_grievances_ward_status', 'grievances', ['ward_id', 'official_status'], unique=False)
    op.create_index(op.f('ix_grievances_ward_id'), 'grievances', ['ward_id'], unique=False)

    # 5. Grievance Assignments
    op.create_table(
        'grievance_assignments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('grievance_id', sa.Integer(), nullable=False),
        sa.Column('officer_id', sa.Integer(), nullable=False),
        sa.Column('assigned_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['grievance_id'], ['grievances.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['officer_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_grievance_assignments_grievance_id'), 'grievance_assignments', ['grievance_id'], unique=False)
    op.create_index(op.f('ix_grievance_assignments_id'), 'grievance_assignments', ['id'], unique=False)
    op.create_index(op.f('ix_grievance_assignments_officer_id'), 'grievance_assignments', ['officer_id'], unique=False)

    # 6. Grievance Timeline
    op.create_table(
        'grievance_timeline',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('grievance_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('detail', sa.Text(), nullable=False),
        sa.Column('actor', sa.String(length=120), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['grievance_id'], ['grievances.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_grievance_timeline_grievance_id'), 'grievance_timeline', ['grievance_id'], unique=False)
    op.create_index(op.f('ix_grievance_timeline_id'), 'grievance_timeline', ['id'], unique=False)

    # 7. Escalation History
    op.create_table(
        'escalation_history',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('alert_code', sa.String(length=40), nullable=False),
        sa.Column('grievance_id', sa.Integer(), nullable=False),
        sa.Column('level', sa.Integer(), nullable=False),
        sa.Column('level_tag', sa.String(length=80), nullable=False),
        sa.Column('officer_name', sa.String(length=120), nullable=False),
        sa.Column('breach_probability', sa.Float(), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('triggered_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('acknowledged_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['grievance_id'], ['grievances.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_escalation_history_alert_code'), 'escalation_history', ['alert_code'], unique=True)
    op.create_index(op.f('ix_escalation_history_grievance_id'), 'escalation_history', ['grievance_id'], unique=False)
    op.create_index(op.f('ix_escalation_history_id'), 'escalation_history', ['id'], unique=False)
    op.create_index(op.f('ix_escalation_history_status'), 'escalation_history', ['status'], unique=False)
    op.create_index('ix_escalation_status_level', 'escalation_history', ['status', 'level'], unique=False)

    # 8. Prediction History
    op.create_table(
        'prediction_history',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('grievance_id', sa.Integer(), nullable=False),
        sa.Column('model_version', sa.String(length=50), nullable=False),
        sa.Column('breach_probability', sa.Float(), nullable=False),
        sa.Column('confidence_pct', sa.Float(), nullable=False),
        sa.Column('risk_tier', sa.String(length=20), nullable=False),
        sa.Column('dynamic_priority_score', sa.Float(), nullable=False),
        sa.Column('contributing_factors_json', sa.Text(), nullable=False),
        sa.Column('recommended_action', sa.Text(), nullable=True),
        sa.Column('predicted_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['grievance_id'], ['grievances.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_prediction_history_grievance_id'), 'prediction_history', ['grievance_id'], unique=False)
    op.create_index(op.f('ix_prediction_history_id'), 'prediction_history', ['id'], unique=False)

    # 9. Duplicate Links
    op.create_table(
        'duplicate_links',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('link_code', sa.String(length=40), nullable=False),
        sa.Column('master_grievance_id', sa.Integer(), nullable=False),
        sa.Column('duplicate_grievance_id', sa.Integer(), nullable=False),
        sa.Column('similarity_score', sa.Float(), nullable=False),
        sa.Column('distance_meters', sa.Float(), nullable=False),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('decided_by_user_id', sa.Integer(), nullable=True),
        sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['decided_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['duplicate_grievance_id'], ['grievances.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['master_grievance_id'], ['grievances.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_duplicate_links_duplicate_grievance_id'), 'duplicate_links', ['duplicate_grievance_id'], unique=False)
    op.create_index(op.f('ix_duplicate_links_id'), 'duplicate_links', ['id'], unique=False)
    op.create_index(op.f('ix_duplicate_links_link_code'), 'duplicate_links', ['link_code'], unique=True)
    op.create_index(op.f('ix_duplicate_links_master_grievance_id'), 'duplicate_links', ['master_grievance_id'], unique=False)
    op.create_index('ix_duplicate_status_similarity', 'duplicate_links', ['status', 'similarity_score'], unique=False)

    # 10. SLA Policies
    op.create_table(
        'sla_policies',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('policy_code', sa.String(length=40), nullable=False),
        sa.Column('department_id', sa.Integer(), nullable=False),
        sa.Column('category', sa.String(length=100), nullable=False),
        sa.Column('statutory_hours', sa.Integer(), nullable=False),
        sa.Column('operational_target_hours', sa.Integer(), nullable=False),
        sa.Column('level1_risk_cutoff', sa.Float(), nullable=False),
        sa.Column('level2_overdue_minutes', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['department_id'], ['departments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_sla_policies_department_id'), 'sla_policies', ['department_id'], unique=False)
    op.create_index(op.f('ix_sla_policies_id'), 'sla_policies', ['id'], unique=False)
    op.create_index(op.f('ix_sla_policies_policy_code'), 'sla_policies', ['policy_code'], unique=True)

    # 11. Audit Logs
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('log_code', sa.String(length=40), nullable=False),
        sa.Column('actor', sa.String(length=150), nullable=False),
        sa.Column('actor_type', sa.String(length=50), nullable=False),
        sa.Column('action', sa.String(length=100), nullable=False),
        sa.Column('target_id', sa.String(length=100), nullable=False),
        sa.Column('detail', sa.Text(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_audit_logs_action'), 'audit_logs', ['action'], unique=False)
    op.create_index(op.f('ix_audit_logs_id'), 'audit_logs', ['id'], unique=False)
    op.create_index(op.f('ix_audit_logs_log_code'), 'audit_logs', ['log_code'], unique=True)
    op.create_index(op.f('ix_audit_logs_target_id'), 'audit_logs', ['target_id'], unique=False)
    op.create_index(op.f('ix_audit_logs_timestamp'), 'audit_logs', ['timestamp'], unique=False)

    # 12. Model Metadata
    op.create_table(
        'model_metadata',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('model_name', sa.String(length=100), nullable=False),
        sa.Column('model_type', sa.String(length=50), nullable=False),
        sa.Column('version', sa.String(length=50), nullable=False),
        sa.Column('metrics_json', sa.Text(), nullable=False),
        sa.Column('artifact_path', sa.String(length=255), nullable=False),
        sa.Column('trained_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_model_active_type', 'model_metadata', ['is_active', 'model_type'], unique=False)
    op.create_index(op.f('ix_model_metadata_id'), 'model_metadata', ['id'], unique=False)
    op.create_index(op.f('ix_model_metadata_model_name'), 'model_metadata', ['model_name'], unique=False)


def downgrade() -> None:
    op.drop_table('model_metadata')
    op.drop_table('audit_logs')
    op.drop_table('sla_policies')
    op.drop_table('duplicate_links')
    op.drop_table('prediction_history')
    op.drop_table('escalation_history')
    op.drop_table('grievance_timeline')
    op.drop_table('grievance_assignments')
    op.drop_table('grievances')
    op.drop_table('users')
    op.drop_table('wards')
    op.drop_table('departments')
