"""posts 조회수 컬럼: views → view_count (기본값 0, NOT NULL, 음수 불가)

기존 views 컬럼에 쌓인 조회수는 그대로 유지된다 (이름만 바뀜).

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-04
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("posts", "views", new_column_name="view_count")
    # 혹시 NULL 이나 음수가 들어가 있으면 제약을 걸기 전에 0 으로 정리
    op.execute("UPDATE posts SET view_count = 0 WHERE view_count IS NULL OR view_count < 0")
    op.alter_column("posts", "view_count", server_default="0", nullable=False)
    op.create_check_constraint(
        "ck_posts_view_count_non_negative", "posts", "view_count >= 0"
    )


def downgrade() -> None:
    op.drop_constraint("ck_posts_view_count_non_negative", "posts", type_="check")
    op.alter_column("posts", "view_count", new_column_name="views")
