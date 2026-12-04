"""
팀 커뮤니티 API — Swagger(/docs)로 팀원 기능(M1·M2·M3·M5)을 눌러 보는 서버

실행 방법 (이 폴더에서, 가상환경 켠 상태):
    pip install -r requirements.txt
    python -m uvicorn main:app --reload
    → 브라우저에서 http://127.0.0.1:8000/docs

- DB 접속 정보는 db.py 와 같은 .env 의 DATABASE_URL 을 쓴다.
- 표 구조는 Alembic 마이그레이션이 만든다 (먼저 `python db.py` 또는 `python -m alembic upgrade head`).
- 규칙(UNIQUE · CHECK · FK)은 DB가 지키고, API는 그 에러를 HTTP 상태 코드로 바꿔 알려 준다.
    UniqueViolation     → 409 Conflict   (좋아요 두 번, 닉네임 · 카테고리 이름 중복)
    CheckViolation      → 400 Bad Request (조회수 음수)
    ForeignKeyViolation → 404 Not Found  (없는 유저 · 글 · 카테고리)
"""
from contextlib import contextmanager

import psycopg
from fastapi import FastAPI, HTTPException
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from db import load_database_url

URL = load_database_url()

app = FastAPI(
    title="2팀 AI들 커뮤니티 API",
    description="기능 추가 마이그레이션(M1 좋아요 · M2 조회수 · M3 카테고리 · M5 닉네임)을 Swagger로 확인하는 서버",
    version="0004_merge",
)


@contextmanager
def db():
    """요청 하나 = 연결 하나. 에러 없이 끝나면 COMMIT, DB 규칙에 걸리면 HTTP 에러로 바꾼다."""
    try:
        with psycopg.connect(URL, row_factory=dict_row) as conn:
            yield conn
    except psycopg.errors.UniqueViolation as e:
        raise HTTPException(409, f"이미 있어요 (UNIQUE 규칙): {e.diag.constraint_name}")
    except psycopg.errors.CheckViolation as e:
        raise HTTPException(400, f"허용되지 않는 값이에요 (CHECK 규칙): {e.diag.constraint_name}")
    except psycopg.errors.ForeignKeyViolation as e:
        raise HTTPException(404, f"연결된 대상이 없어요 (외래키 규칙): {e.diag.constraint_name}")


def one_or_404(row, what: str):
    if row is None:
        raise HTTPException(404, f"{what}을(를) 찾을 수 없어요")
    return row


# ─────────────────────────────────────────────
# 기본: 유저 · 게시글 · 댓글 보기
# ─────────────────────────────────────────────
@app.get("/users", tags=["기본"], summary="유저 목록")
def list_users(limit: int = 10):
    with db() as conn:
        return conn.execute(
            "SELECT id, username, nickname, email, team_id FROM users ORDER BY id LIMIT %s", (limit,)
        ).fetchall()


@app.get("/posts", tags=["기본"], summary="게시글 목록 (카테고리로 거르기 가능)")
def list_posts(category_id: int | None = None, limit: int = 10):
    with db() as conn:
        return conn.execute(
            """SELECT p.id, p.title, u.nickname AS author, c.name AS category, p.view_count,
                      (SELECT COUNT(*) FROM likes l WHERE l.post_id = p.id) AS likes
               FROM posts p
               JOIN users u ON u.id = p.user_id
               LEFT JOIN categories c ON c.id = p.category_id
               WHERE %(cat)s::int IS NULL OR p.category_id = %(cat)s
               ORDER BY p.id LIMIT %(limit)s""",
            {"cat": category_id, "limit": limit},
        ).fetchall()


@app.get("/posts/{post_id}/comments", tags=["기본"], summary="글의 댓글")
def list_comments(post_id: int):
    with db() as conn:
        return conn.execute(
            """SELECT c.id, u.nickname AS author, c.content, c.created_at
               FROM comments c JOIN users u ON u.id = c.user_id
               WHERE c.post_id = %s ORDER BY c.id""",
            (post_id,),
        ).fetchall()


# ─────────────────────────────────────────────
# M1 좋아요 (likes 테이블, 같은 사람이 같은 글에 한 번만) — choi
# ─────────────────────────────────────────────
@app.post("/posts/{post_id}/likes", status_code=201, tags=["M1 좋아요"], summary="좋아요 누르기 (두 번 누르면 409)")
def add_like(post_id: int, user_id: int):
    with db() as conn:
        conn.execute("INSERT INTO likes (user_id, post_id) VALUES (%s, %s)", (user_id, post_id))
        n = conn.execute("SELECT COUNT(*) AS n FROM likes WHERE post_id = %s", (post_id,)).fetchone()["n"]
    return {"post_id": post_id, "user_id": user_id, "liked": True, "likes": n}


@app.delete("/posts/{post_id}/likes", tags=["M1 좋아요"], summary="좋아요 취소")
def remove_like(post_id: int, user_id: int):
    with db() as conn:
        cur = conn.execute("DELETE FROM likes WHERE user_id = %s AND post_id = %s", (user_id, post_id))
        if cur.rowcount == 0:
            raise HTTPException(404, "누른 좋아요가 없어요")
    return {"post_id": post_id, "user_id": user_id, "liked": False}


@app.get("/posts/{post_id}/likes", tags=["M1 좋아요"], summary="글의 좋아요 수 · 누른 사람")
def get_likes(post_id: int):
    with db() as conn:
        rows = conn.execute(
            """SELECT u.id AS user_id, u.nickname FROM likes l JOIN users u ON u.id = l.user_id
               WHERE l.post_id = %s ORDER BY l.id""",
            (post_id,),
        ).fetchall()
    return {"post_id": post_id, "likes": len(rows), "users": rows}


# ─────────────────────────────────────────────
# M2 조회수 (posts.view_count, 기본값 0, 음수 불가) — hong
# ─────────────────────────────────────────────
@app.get("/posts/{post_id}", tags=["M2 조회수"], summary="글 하나 보기 (볼 때마다 조회수 +1)")
def read_post(post_id: int):
    with db() as conn:
        return one_or_404(
            conn.execute(
                """UPDATE posts SET view_count = view_count + 1 WHERE id = %s
                   RETURNING id, title, content, view_count, category_id, user_id""",
                (post_id,),
            ).fetchone(),
            "글",
        )


class ViewCountIn(BaseModel):
    view_count: int = Field(description="음수를 넣으면 DB의 CHECK(view_count >= 0)가 막아요 → 400")


@app.put("/posts/{post_id}/view-count", tags=["M2 조회수"], summary="조회수 직접 바꾸기 (음수면 400)")
def set_view_count(post_id: int, body: ViewCountIn):
    with db() as conn:
        return one_or_404(
            conn.execute(
                "UPDATE posts SET view_count = %s WHERE id = %s RETURNING id, title, view_count",
                (body.view_count, post_id),
            ).fetchone(),
            "글",
        )


# ─────────────────────────────────────────────
# M3 카테고리 (categories 테이블 + posts.category_id FK) — ks
# ─────────────────────────────────────────────
@app.get("/categories", tags=["M3 카테고리"], summary="카테고리 목록 + 글 수")
def list_categories():
    with db() as conn:
        return conn.execute(
            """SELECT c.id, c.name, c.description, COUNT(p.id) AS posts
               FROM categories c LEFT JOIN posts p ON p.category_id = c.id
               GROUP BY c.id ORDER BY c.id"""
        ).fetchall()


class CategoryIn(BaseModel):
    name: str = Field(examples=["스터디 모집"])
    description: str | None = None


@app.post("/categories", status_code=201, tags=["M3 카테고리"], summary="카테고리 추가 (이름 중복이면 409)")
def add_category(body: CategoryIn):
    with db() as conn:
        return conn.execute(
            "INSERT INTO categories (name, description) VALUES (%s, %s) RETURNING id, name, description",
            (body.name, body.description),
        ).fetchone()


class PostCategoryIn(BaseModel):
    category_id: int | None = Field(description="없는 번호면 외래키가 막아요 → 404, null 이면 카테고리 없음")


@app.patch("/posts/{post_id}/category", tags=["M3 카테고리"], summary="글의 카테고리 바꾸기 (없는 카테고리면 404)")
def set_post_category(post_id: int, body: PostCategoryIn):
    with db() as conn:
        return one_or_404(
            conn.execute(
                "UPDATE posts SET category_id = %s WHERE id = %s RETURNING id, title, category_id",
                (body.category_id, post_id),
            ).fetchone(),
            "글",
        )


# ─────────────────────────────────────────────
# M5 닉네임 (users.nickname, 중복 불가) — kmkngchl
# ─────────────────────────────────────────────
@app.get("/users/by-nickname/{nickname}", tags=["M5 닉네임"], summary="닉네임으로 유저 찾기")
def find_by_nickname(nickname: str):
    with db() as conn:
        return one_or_404(
            conn.execute("SELECT id, username, nickname, email FROM users WHERE nickname = %s", (nickname,)).fetchone(),
            "유저",
        )


class NicknameIn(BaseModel):
    nickname: str = Field(examples=["졸린판다"], description="다른 사람이 쓰는 닉네임이면 409")


@app.patch("/users/{user_id}/nickname", tags=["M5 닉네임"], summary="닉네임 바꾸기 (중복이면 409)")
def set_nickname(user_id: int, body: NicknameIn):
    with db() as conn:
        return one_or_404(
            conn.execute(
                "UPDATE users SET nickname = %s WHERE id = %s RETURNING id, username, nickname",
                (body.nickname, user_id),
            ).fetchone(),
            "유저",
        )
