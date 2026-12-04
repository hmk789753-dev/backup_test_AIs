"""
시드(더미) 데이터 넣기

db.py 로 테이블을 만든 뒤, 테이블 구조는 그대로 두고 데이터만 다시 채운다.
    teams 50개 → users 50개 → posts 50개 → comments 50개 (외래키 순서대로)
    categories 5개 → posts.category_id 를 id 순서대로 돌아가며 배정

실행 방법 (이 폴더에서):
    python seed.py            # 기존 데이터를 비우고 50개씩 다시 넣기
    python seed.py --seed 7   # 다른 랜덤 시드로 다른 데이터 만들기

    - 테이블이 아직 없으면 먼저 `python db.py` 를 실행하라고 안내한다.
    - TRUNCATE ... RESTART IDENTITY 로 id 를 1번부터 다시 매기기 때문에
      더미 데이터의 외래키(1~50번)가 항상 올바르게 연결된다.
    - 같은 시드(기본 42)면 팀원 모두 똑같은 데이터를 갖게 된다.

접속 정보와 더미 데이터 재료는 db.py 의 것을 그대로 가져다 쓴다.
"""
import argparse
import random

import psycopg
from psycopg import sql

from db import (
    ASSIGN_POST_CATEGORY_SQL,
    CATEGORIES,
    load_database_url,
    make_comments,
    make_likes,
    make_posts,
    make_teams,
    make_users,
)

TABLES = ["teams", "users", "posts", "comments", "categories", "likes"]


def check_tables_exist(cur) -> None:
    """시드를 넣을 테이블이 모두 있는지 확인한다."""
    cur.execute(
        """SELECT table_name FROM information_schema.tables
           WHERE table_schema = 'public' AND table_name = ANY(%s)""",
        (TABLES,),
    )
    found = {row[0] for row in cur.fetchall()}
    missing = [t for t in TABLES if t not in found]
    if missing:
        raise SystemExit(
            f"테이블이 없습니다: {', '.join(missing)}\n먼저 `python db.py` 로 테이블을 만들어 주세요."
        )


def seed(cur) -> None:
    # 기존 데이터 비우기 + id(SERIAL) 번호를 1부터 다시 시작
    cur.execute("TRUNCATE likes, comments, posts, categories, users, teams RESTART IDENTITY CASCADE")

    # %s 자리에 값을 안전하게 끼워 넣는다 (SQL 인젝션 방지)
    cur.executemany(
        "INSERT INTO teams (name, description) VALUES (%s, %s)",
        make_teams(),
    )
    cur.executemany(
        "INSERT INTO users (team_id, username, email, age, nickname) VALUES (%s, %s, %s, %s, %s)",
        make_users(),
    )
    cur.executemany(
        """INSERT INTO posts (user_id, title, content, view_count, created_at)
           VALUES (%s, %s, %s, %s, NOW() - make_interval(days => %s))""",
        make_posts(),
    )
    cur.executemany(
        "INSERT INTO comments (post_id, user_id, content) VALUES (%s, %s, %s)",
        make_comments(),
    )
    cur.executemany(
        "INSERT INTO categories (name, description) VALUES (%s, %s)",
        CATEGORIES,
    )
    cur.execute(ASSIGN_POST_CATEGORY_SQL)
    cur.executemany(
        "INSERT INTO likes (user_id, post_id) VALUES (%s, %s)",
        make_likes(),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="팀 DB에 시드 데이터를 넣습니다.")
    parser.add_argument("--seed", type=int, default=42, help="랜덤 시드 (기본 42)")
    args = parser.parse_args()

    random.seed(args.seed)  # 같은 시드 → 같은 데이터
    url = load_database_url()

    # with 블록이 에러 없이 끝나면 자동 COMMIT, 에러가 나면 자동 ROLLBACK
    with psycopg.connect(url) as conn:
        with conn.cursor() as cur:
            check_tables_exist(cur)
            seed(cur)
            print(f"시드 데이터 입력 완료 (seed={args.seed})")

            for table in TABLES:
                cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table)))
                print(f"  {table:<9}: {cur.fetchone()[0]}개")


if __name__ == "__main__":
    main()
