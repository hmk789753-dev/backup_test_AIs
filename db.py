"""
팀 미션용 PostgreSQL DB 만들기

테이블 4개를 만들고, 각각 더미 데이터를 50개씩 넣는다.
    teams    (팀)       50개
    users    (유저)     50개  → 각 유저는 하나의 팀에 속함
    posts    (게시글)   50개  → 각 게시글은 작성자(유저)가 있음
    comments (댓글)     50개  → 각 댓글은 어떤 게시글에, 어떤 유저가 단 것
    categories (카테고리) 5개  → 각 게시글은 카테고리 하나에 속함 (0003 마이그레이션)

관계(외래키) 그림:
    teams 1 ── N users 1 ── N posts 1 ── N comments
                     └──────────────── N comments (댓글 작성자)

실행 방법 (이 폴더에서):
    python db.py

    - DB(team_db)가 없으면 자동으로 만든다.
    - 실행할 때마다 테이블을 지우고 새로 만들기 때문에 항상 50개씩으로 초기화된다.
    - 테이블 구조는 migrations/versions/ 의 Alembic 마이그레이션으로 만든다.
      (스키마를 바꿀 땐 이 파일이 아니라 새 마이그레이션을 추가할 것)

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
# 2. 테이블 초기화
# ─────────────────────────────────────────────
# 테이블 구조(CREATE TABLE)는 Alembic 마이그레이션(migrations/versions/)이 담당한다.
# 여기서는 기존 테이블과 마이그레이션 기록(alembic_version)을 모두 지운 뒤
# `alembic upgrade head` 로 최신 스키마를 처음부터 다시 만든다.
RESET_SQL = "DROP TABLE IF EXISTS likes, comments, posts, categories, users, teams, alembic_version CASCADE"


def reset_schema(url: str) -> None:
    """테이블을 전부 지우고 마이그레이션을 처음부터 끝까지(head) 적용한다."""
    from alembic import command
    from alembic.config import Config

    with psycopg.connect(url) as conn:
        conn.execute(RESET_SQL)
    command.upgrade(Config(str(Path(__file__).with_name("alembic.ini"))), "head")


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
CATEGORIES = [
    ("공지", "운영진 공지사항"),
    ("질문", "궁금한 점을 물어보는 곳"),
    ("정보공유", "공부 자료와 팁 공유"),
    ("자유", "자유롭게 이야기하는 곳"),
    ("후기", "스터디·프로젝트 후기"),
]
# 게시글 id 순서대로 카테고리를 돌아가며 배정 (random 을 안 써서 기존 더미 데이터가 그대로 유지됨)
ASSIGN_POST_CATEGORY_SQL = (
    "UPDATE posts SET category_id = (id - 1) % (SELECT COUNT(*) FROM categories) + 1"
)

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


# M5 닉네임: '형용사 + 동물' 조합 (migrations/versions/0003_users_nickname.py 와 같은 재료)
NICK_ADJECTIVES = [
    "졸린", "용감한", "배고픈", "수줍은", "신나는", "느긋한", "똑똑한", "엉뚱한", "반짝이는", "조용한",
    "씩씩한", "귀여운", "날쌘", "포근한", "행복한", "부지런한", "까칠한", "명랑한", "듬직한", "새침한",
]
NICK_ANIMALS = [
    "판다", "고양이", "강아지", "토끼", "여우", "다람쥐", "펭귄", "수달", "부엉이", "코알라",
    "햄스터", "고래", "돌고래", "사자", "호랑이", "거북이", "너구리", "알파카", "미어캣", "치타",
]


def make_nicknames(count: int, rng: random.Random) -> list[str]:
    """서로 겹치지 않는 무작위 닉네임 count 개 (조합이 모자라면 뒤에 번호를 붙임)"""
    base = [a + b for a in NICK_ADJECTIVES for b in NICK_ANIMALS]
    rng.shuffle(base)
    result = base[:count]
    used = set(result)
    while len(result) < count:
        name = f"{rng.choice(base)}{rng.randint(1, 9999)}"
        if name not in used:
            used.add(name)
            result.append(name)
    return result


def make_users():
    """유저 50명: 각자 1~50번 팀 중 하나에 랜덤 배정 + 겹치지 않는 닉네임"""
    # 닉네임은 별도 Random(42) 로 만든다
    #   → 다른 더미 데이터(이름, 팀, 나이 ...)의 랜덤 순서가 바뀌지 않고,
    #     마이그레이션(0003)으로 채운 닉네임과 똑같은 결과가 나온다
    nicknames = make_nicknames(COUNT, random.Random(42))
    users = []
    for i in range(1, COUNT + 1):
        name = random.choice(LAST_NAMES) + random.choice(FIRST_NAMES)
        username = f"{name}{i}"          # 이름이 겹쳐도 번호로 구분 (UNIQUE 제약)
        email = f"user{i}@example.com"
        team_id = random.randint(1, COUNT)
        age = random.randint(20, 40)
        users.append((team_id, username, email, age, nicknames[i - 1]))
    return users


def make_posts():
    """게시글 50개: 작성자는 1~50번 유저 중 랜덤"""
    posts = []
    for i in range(1, COUNT + 1):
        topic = random.choice(TOPICS)
        title = random.choice(TITLE_TEMPLATES).format(t=topic)
        content = f"{i}번째 게시글입니다. 오늘은 {topic}에 대해 이야기해 볼게요."
        user_id = random.randint(1, COUNT)
        view_count = random.randint(0, 500)
        # 최근 30일 안의 랜덤한 시간
        days_ago = random.randint(0, 30)
        posts.append((user_id, title, content, view_count, days_ago))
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


LIKE_COUNT = 100  # M1 좋아요 더미 개수


def make_likes():
    """좋아요 100개: 겹치지 않는 (user_id, post_id) 쌍 (UNIQUE 제약 때문에 같은 쌍은 한 번만)

    별도 Random(100) 을 써서 다른 더미 데이터(유저·글·댓글)의 랜덤 순서는 바뀌지 않는다.
    """
    pairs = [(u, p) for u in range(1, COUNT + 1) for p in range(1, COUNT + 1)]
    return random.Random(100).sample(pairs, LIKE_COUNT)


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
    reset_schema(url)
    print("테이블 생성 완료 (alembic upgrade head): teams, users, posts, comments, categories")

    # with 블록이 에러 없이 끝나면 자동 COMMIT, 에러가 나면 자동 ROLLBACK
    with psycopg.connect(url) as conn:
        with conn.cursor() as cur:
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

            # 잘 들어갔는지 개수 확인
            for table in ["teams", "users", "posts", "comments", "categories", "likes"]:
                cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table)))
                print(f"  {table:<9}: {cur.fetchone()[0]}개")

    print("완료!")


if __name__ == "__main__":
    main()
