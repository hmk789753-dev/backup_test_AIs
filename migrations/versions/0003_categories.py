"""카테고리: categories 테이블 + posts.category_id 외래키

    categories 1 ── N posts

- categories.name 은 중복 불가 (UNIQUE)
- posts.category_id 는 NULL 허용 → 기존 게시글은 '미분류(NULL)' 로 남는다
- 카테고리를 지우면 그 카테고리의 게시글은 지워지지 않고 category_id 만 NULL 이 된다
  (ON DELETE SET NULL)

Revision ID: 0003_categories
Revises: 0002
Create Date: 2026-12-04
"""
import sqlalchemy as sa
from alembic import op

# 다른 팀원도 0002 다음으로 "0003" 을 만들 수 있으므로, 리비전 ID 가 겹치지 않게
# 기능 이름을 붙인다. (ID 가 겹치면 multiple heads 보다 더 고치기 어려운 에러가 난다)
revision = "0003_categories"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("created_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("name", name="uq_categories_name"),
    )

    op.add_column("posts", sa.Column("category_id", sa.Integer, nullable=True))
    op.create_foreign_key(
        "fk_posts_category_id",
        "posts", "categories",
        ["category_id"], ["id"],
        ondelete="SET NULL",
    )
    # 카테고리별 게시글 조회(WHERE category_id = ?) 를 빠르게
    op.create_index("idx_posts_category_id", "posts", ["category_id"])


def downgrade() -> None:
    # 만든 순서의 반대로: 인덱스 → FK → 컬럼 → 테이블
    op.drop_index("idx_posts_category_id", table_name="posts")
    op.drop_constraint("fk_posts_category_id", "posts", type_="foreignkey")
    op.drop_column("posts", "category_id")
    op.drop_table("categories")
