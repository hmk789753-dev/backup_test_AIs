"""baseline: teams, users, posts, comments (db.py 로 만들던 초기 스키마)

IF NOT EXISTS 를 써서, 이미 db.py 로 테이블을 만든 DB 에서도
그대로 `alembic upgrade head` 를 실행할 수 있다.

Revision ID: 0001
Revises:
Create Date: 2026-12-04
"""
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS teams (
            id          SERIAL PRIMARY KEY,
            name        VARCHAR(50)  NOT NULL UNIQUE,
            description TEXT,
            created_at  TIMESTAMP    NOT NULL DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS users (
            id         SERIAL PRIMARY KEY,
            team_id    INTEGER      REFERENCES teams(id) ON DELETE SET NULL,
            username   VARCHAR(50)  NOT NULL UNIQUE,
            email      VARCHAR(100) NOT NULL UNIQUE,
            age        INTEGER      CHECK (age > 0),
            created_at TIMESTAMP    NOT NULL DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS posts (
            id         SERIAL PRIMARY KEY,
            user_id    INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title      VARCHAR(200) NOT NULL,
            content    TEXT         NOT NULL,
            views      INTEGER      NOT NULL DEFAULT 0,
            created_at TIMESTAMP    NOT NULL DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS comments (
            id         SERIAL PRIMARY KEY,
            post_id    INTEGER   NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
            user_id    INTEGER   NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            content    TEXT      NOT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT NOW()
        );

        CREATE INDEX IF NOT EXISTS idx_users_team_id    ON users(team_id);
        CREATE INDEX IF NOT EXISTS idx_posts_user_id    ON posts(user_id);
        CREATE INDEX IF NOT EXISTS idx_comments_post_id ON comments(post_id);
        CREATE INDEX IF NOT EXISTS idx_comments_user_id ON comments(user_id);
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS comments, posts, users, teams CASCADE")
