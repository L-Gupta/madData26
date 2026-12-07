"""Persist versioned projected-pose measurements.

Revision ID: 0003_pose_report
Revises: 0002_enable_rls
"""

import sqlalchemy as sa
from alembic import op

revision = "0003_pose_report"
down_revision = "0002_enable_rls"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("body_analysis", sa.Column("pose_report", sa.JSON(), nullable=True))


def downgrade():
    op.drop_column("body_analysis", "pose_report")
