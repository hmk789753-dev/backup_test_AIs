"""M5 users 닉네임 컬럼: nickname (무작위 생성, UNIQUE)

현재 유저 수만큼 '형용사 + 동물' 닉네임(예: 졸린판다, 용감한고양이)을 무작위로 만들어 채운다.
    - 20 x 20 = 400가지 조합, 유저가 더 많으면 뒤에 번호를 붙여 (예: 졸린판다7) 겹치지 않게 한다.
    - 랜덤 시드를 42 로 고정해서 팀원 모두 똑같은 닉네임을 갖게 된다.
    - nickname 은 NULL 허용: seed.py 처럼 닉네임 없이 유저를 넣는 코드가 깨지지 않게 한다.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-04
"""
import random

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

ADJECTIVES = [
    "졸린", "용감한", "배고픈", "수줍은", "신나는", "느긋한", "똑똑한", "엉뚱한", "반짝이는", "조용한",
    "씩씩한", "귀여운", "날쌘", "포근한", "행복한", "부지런한", "까칠한", "명랑한", "듬직한", "새침한",
]
ANIMALS = [
    "판다", "고양이", "강아지", "토끼", "여우", "다람쥐", "펭귄", "수달", "부엉이", "코알라",
    "햄스터", "고래", "돌고래", "사자", "호랑이", "거북이", "너구리", "알파카", "미어캣", "치타",
]


def make_nicknames(count: int, rng: random.Random) -> list[str]:
    """서로 겹치지 않는 무작위 닉네임 count 개를 만든다."""
    base = [a + b for a in ADJECTIVES for b in ANIMALS]
    rng.shuffle(base)
    result = base[:count]  # 1차: 번호 없는 조합부터 사용
    used = set(result)
    while len(result) < count:  # 2차: 조합이 모자라면 번호를 붙인다
        name = f"{rng.choice(base)}{rng.randint(1, 9999)}"
        if name not in used:
            used.add(name)
            result.append(name)
    return result


def upgrade() -> None:
    op.add_column("users", sa.Column("nickname", sa.String(50), nullable=True))

    # 현재 유저 수만큼 닉네임을 만들어 id 순서대로 채운다
    conn = op.get_bind()
    user_ids = [row[0] for row in conn.execute(sa.text("SELECT id FROM users ORDER BY id"))]
    if user_ids:
        nicknames = make_nicknames(len(user_ids), random.Random(42))
        conn.execute(
            sa.text("UPDATE users SET nickname = :nickname WHERE id = :id"),
            [{"nickname": n, "id": i} for n, i in zip(nicknames, user_ids)],
        )

    op.create_unique_constraint("uq_users_nickname", "users", ["nickname"])


def downgrade() -> None:
    op.drop_constraint("uq_users_nickname", "users", type_="unique")
    op.drop_column("users", "nickname")
