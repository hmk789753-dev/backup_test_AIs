"""merge M1 likes + M3 categories + M5 nickname

Revision ID: 0004_merge
Revises: 0003_categories, 0003, m1_likes
Create Date: 2026-12-04 16:10:11.019132

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0004_merge'
down_revision: Union[str, Sequence[str], None] = ('0003_categories', '0003', 'm1_likes')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
