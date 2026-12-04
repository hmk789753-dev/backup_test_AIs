"""M1 좋아요: likes 테이블 (같은 사람이 같은 글에 한 번만)

- user_id, post_id 는 users / posts 를 가리키는 외래키 (유저·글이 지워지면 좋아요도 같이 삭제)
- (user_id, post_id) UNIQUE → 같은 사람이 같은 글에 두 번 누르면 DB가 막는다

Revision ID: m1_likes
Revises: 0002
Create Date: 2026-12-04 16:03:24.663636

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'm1_likes'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """likes 테이블 만들기."""
    op.create_table(
        "likes",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("post_id", sa.Integer, sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        # 같은 사람이 같은 글에 한 번만
        sa.UniqueConstraint("user_id", "post_id", name="uq_likes_user_post"),
    )
    # 글별 좋아요 수를 셀 때 빠르게
    op.create_index("idx_likes_post_id", "likes", ["post_id"])


def downgrade() -> None:
    """likes 테이블 지우기 (인덱스도 같이 사라짐)."""
    op.drop_table("likes")
