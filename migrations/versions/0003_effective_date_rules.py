"""правила для даты и времени показателя (FMT-003, RNG-004)

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    rule = sa.table("validation_rule", sa.column("code", sa.String), sa.column("group_name", sa.String),
                    sa.column("level", sa.String), sa.column("description", sa.String))
    op.bulk_insert(rule, [
        {"code": "FMT-003", "group_name": "формат", "level": "error",
         "description": "Неверный формат даты и времени показателя"},
        {"code": "RNG-004", "group_name": "диапазон", "level": "error",
         "description": "Дата и время показателя в будущем"},
    ])


def downgrade():
    op.execute("DELETE FROM validation_rule WHERE code IN ('FMT-003', 'RNG-004')")
