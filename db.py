"""
팀 미션용 PostgreSQL DB 만들기

테이블 4개를 만들고, 각각 더미 데이터를 50개씩 넣는다.
    teams    (팀)       50개
    users    (유저)     50개  → 각 유저는 하나의 팀에 속함
    posts    (게시글)   50개  → 각 게시글은 작성자(유저)가 있음
    comments (댓글)     50개  → 각 댓글은 어떤 게시글에, 어떤 유저가 단 것

관계(외래키) 그림:
    teams 1 ── N users 1 ── N posts 1 ── N comments
                     └──────────────── N comments (댓글 작성자)

실행 방법 (이 폴더에서):
    python db.py

    - DB(team_db)가 없으면 자동으로 만든다.
    - 실행할 때마다 테이블을 지우고 새로 만들기 때문에 항상 50개씩으로 초기화된다.

접속 정보는 같은 폴더의 .env 파일의 DATABASE_URL 을 사용한다. (.env.example 참고)
"""
import os
import random
from pathlib import Path

import psycopg
from psycopg import sql

# ─────────────────────────────────────────────
# 1. 접속 정보 읽기
# ─────────────────────────────────────────────
DEFAULT_URL = "postgresql://postgres:password@localhost:5432/team_db"


def load_database_url() -> str:
    """.env 파일(또는 환경변수)에서 DATABASE_URL 을 읽어온다."""
    env_file = Path(__file__).with_name(".env")
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("DATABASE_URL="):
                os.environ.setdefault("DATABASE_URL", line.split("=", 1)[1].strip())
    url = os.environ.get("DATABASE_URL", DEFAULT_URL)
    # SQLAlchemy 형식(postgresql+psycopg://)으로 적어도 psycopg 가 읽을 수 있게 바꿔준다
    return url.replace("postgresql+psycopg://", "postgresql://")


# ─────────────────────────────────────────────
# 2. 테이블 만드는 SQL
# ─────────────────────────────────────────────
# DROP ... CASCADE : 기존 테이블이 있으면 연결된 것까지 같이 지운다 (초기화용)
# SERIAL           : 1, 2, 3 ... 자동으로 증가하는 번호
# REFERENCES       : 외래키 - 다른 테이블의 id 만 들어갈 수 있게 막아준다
# ON DELETE CASCADE: 부모(예: 게시글)가 지워지면 자식(댓글)도 같이 지워진다
SCHEMA_SQL = """
DROP TABLE IF EXISTS comments, posts, users, teams CASCADE;

CREATE TABLE teams (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(50)  NOT NULL UNIQUE,
    description TEXT,
    created_at  TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE TABLE users (
    id         SERIAL PRIMARY KEY,
    team_id    INTEGER      REFERENCES teams(id) ON DELETE SET NULL,
    username   VARCHAR(50)  NOT NULL UNIQUE,
    email      VARCHAR(100) NOT NULL UNIQUE,
    age        INTEGER      CHECK (age > 0),
    created_at TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE TABLE posts (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title      VARCHAR(200) NOT NULL,
    content    TEXT         NOT NULL,
    views      INTEGER      NOT NULL DEFAULT 0,
    created_at TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE TABLE comments (
    id         SERIAL PRIMARY KEY,
    post_id    INTEGER   NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    user_id    INTEGER   NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content    TEXT      NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 자주 JOIN 하는 외래키 컬럼에 인덱스를 걸어 조회를 빠르게
CREATE INDEX idx_users_team_id    ON users(team_id);
CREATE INDEX idx_posts_user_id    ON posts(user_id);
CREATE INDEX idx_comments_post_id ON comments(post_id);
CREATE INDEX idx_comments_user_id ON comments(user_id);
"""

# ─────────────────────────────────────────────
# 3. 더미 데이터 재료
# ─────────────────────────────────────────────
COUNT = 50  # 테이블마다 넣을 개수

TEAM_WORDS = ["불꽃", "번개", "바다", "하늘", "별빛", "태양", "달빛", "구름", "바람", "숲"]
TEAM_SUFFIX = ["개발팀", "코딩단", "스터디", "크루", "연구소"]

LAST_NAMES = ["김", "이", "박", "최", "정", "강", "조", "윤", "장", "임"]
FIRST_NAMES = ["민준", "서연", "도윤", "지우", "하준", "서윤", "시우", "지민", "예준", "하은"]

TOPICS = ["파이썬", "SQL", "PostgreSQL", "FastAPI", "JOIN", "인덱스", "트랜잭션", "Git", "알고리즘", "웹 크롤링"]
TITLE_TEMPLATES = [
    "{t} 처음 공부해봤어요",
    "{t} 질문 있습니다",
    "{t} 정리 노트 공유",
    "{t} 에러 해결 방법",
    "{t} 추천 자료 있나요?",
]
COMMENT_TEXTS = [
    "좋은 글 감사합니다!",
    "저도 같은 문제 겪었어요.",
    "정리 잘 하셨네요 👍",
    "혹시 버전이 어떻게 되나요?",
    "덕분에 해결했습니다.",
    "공식 문서도 같이 보시면 좋아요.",
    "다음 글도 기대할게요!",
]


def make_teams():
    """팀 50개: '불꽃 개발팀', '번개 코딩단' ... (10단어 x 5접미사 = 정확히 50개 조합)"""
    teams = []
    for word in TEAM_WORDS:
        for suffix in TEAM_SUFFIX:
            name = f"{word} {suffix}"
            teams.append((name, f"{name}입니다. 함께 성장해요!"))
    return teams


def make_users():
    """유저 50명: 각자 1~50번 팀 중 하나에 랜덤 배정"""
    users = []
    for i in range(1, COUNT + 1):
        name = random.choice(LAST_NAMES) + random.choice(FIRST_NAMES)
        username = f"{name}{i}"          # 이름이 겹쳐도 번호로 구분 (UNIQUE 제약)
        email = f"user{i}@example.com"
        team_id = random.randint(1, COUNT)
        age = random.randint(20, 40)
        users.append((team_id, username, email, age))
    return users


def make_posts():
    """게시글 50개: 작성자는 1~50번 유저 중 랜덤"""
    posts = []
    for i in range(1, COUNT + 1):
        topic = random.choice(TOPICS)
        title = random.choice(TITLE_TEMPLATES).format(t=topic)
        content = f"{i}번째 게시글입니다. 오늘은 {topic}에 대해 이야기해 볼게요."
        user_id = random.randint(1, COUNT)
        views = random.randint(0, 500)
        # 최근 30일 안의 랜덤한 시간
        days_ago = random.randint(0, 30)
        posts.append((user_id, title, content, views, days_ago))
    return posts


def make_comments():
    """댓글 50개: 랜덤 게시글에 랜덤 유저가 작성"""
    comments = []
    for _ in range(COUNT):
        post_id = random.randint(1, COUNT)
        user_id = random.randint(1, COUNT)
        content = random.choice(COMMENT_TEXTS)
        comments.append((post_id, user_id, content))
    return comments


# ─────────────────────────────────────────────
# 4. 실행
# ─────────────────────────────────────────────
def create_database_if_missing(url: str) -> None:
    """접속할 DB(예: team_db)가 없으면 기본 DB(postgres)에 붙어서 만들어 준다."""
    info = psycopg.conninfo.conninfo_to_dict(url)
    db_name = info.get("dbname", "team_db")
    info["dbname"] = "postgres"
    # CREATE DATABASE 는 트랜잭션 안에서 못 쓰므로 autocommit=True
    with psycopg.connect(**info, autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,)).fetchone()
        if not exists:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name)))
            print(f"DB '{db_name}' 생성 완료")


def main() -> None:
    random.seed(42)  # 매번 똑같은 더미 데이터가 나오게 고정 (팀원끼리 결과 비교가 쉬움)
    url = load_database_url()
    create_database_if_missing(url)

    # with 블록이 에러 없이 끝나면 자동 COMMIT, 에러가 나면 자동 ROLLBACK
    with psycopg.connect(url) as conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)
            print("테이블 생성 완료: teams, users, posts, comments")

            # %s 자리에 값을 안전하게 끼워 넣는다 (SQL 인젝션 방지)
            cur.executemany(
                "INSERT INTO teams (name, description) VALUES (%s, %s)",
                make_teams(),
            )
            cur.executemany(
                "INSERT INTO users (team_id, username, email, age) VALUES (%s, %s, %s, %s)",
                make_users(),
            )
            cur.executemany(
                """INSERT INTO posts (user_id, title, content, views, created_at)
                   VALUES (%s, %s, %s, %s, NOW() - make_interval(days => %s))""",
                make_posts(),
            )
            cur.executemany(
                "INSERT INTO comments (post_id, user_id, content) VALUES (%s, %s, %s)",
                make_comments(),
            )

            # 잘 들어갔는지 개수 확인
            for table in ["teams", "users", "posts", "comments"]:
                cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table)))
                print(f"  {table:<9}: {cur.fetchone()[0]}개")

    print("완료!")


if __name__ == "__main__":
    main()
