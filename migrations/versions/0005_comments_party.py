"""comments 내용 전부 변경: '2팀 AI들 12월도 파팅합시다'

데이터만 바꾸는 마이그레이션 (테이블 구조는 그대로).
    - upgrade 시점에 DB 에 있는 댓글 전부의 content 를 같은 문장으로 바꾼다.
    - downgrade 는 원래 댓글을 기억하지 않으므로 아무것도 하지 않는다.
      원래 댓글로 되돌리려면 `python seed.py` 로 더미 데이터를 다시 넣으면 된다.

Revision ID: 0005_comments_party
Revises: 0004_merge
Create Date: 2026-12-04
"""
import sqlalchemy as sa
from alembic import op

revision = "0005_comments_party"
down_revision = "0004_merge"
branch_labels = None
depends_on = None

PARTY_MESSAGE = "2팀 AI들 12월도 파팅합시다"


def upgrade() -> None:
    op.get_bind().execute(
        sa.text("UPDATE comments SET content = :content"),
        {"content": PARTY_MESSAGE},
    )


def downgrade() -> None:
    # 원래 댓글 내용은 복구할 수 없음 → python seed.py 로 다시 채우기
    pass
