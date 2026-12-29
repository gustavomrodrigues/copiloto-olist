"""schema inicial

Revision ID: 0001
Revises:
Create Date: 2026-12-29 11:03:43.415409

"""

from collections.abc import Sequence
from pathlib import Path

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(Path("sql/001_schema.sql").read_text())


def downgrade() -> None:
    op.execute("DROP TABLE order_items, orders, customers")
