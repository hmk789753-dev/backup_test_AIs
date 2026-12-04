# 기능 추가 마이그레이션 & 충돌(multiple heads) 해결 기록

## 1. 담당과 리비전

| 과제 | 담당 브랜치 | 리비전 ID | 파일 | 내용 |
|---|---|---|---|---|
| M1 좋아요 | `choi` | `m1_likes` | `m1_likes_m1_likes.py` | `likes` 테이블, `(user_id, post_id)` UNIQUE |
| M2 조회수 | `main` | `0002` | `0002_posts_view_count.py` | `posts.view_count` 기본값 0, CHECK `>= 0` |
| M3 카테고리 | `261204.ㅔㅛ` | `0003_categories` | `0003_categories.py` | `categories` 테이블 + `posts.category_id` FK (ON DELETE SET NULL) |
| M4 댓글 숨김 | - | - | - | (아직 안 올라옴) |
| M5 닉네임 | `kmkngchl` | `0003` | `0003_users_nickname.py` | `users.nickname` UNIQUE |

세 사람 모두 `down_revision = "0002"` 로, 같은 부모 위에 각자 마이그레이션을 만들었다.

```
            ┌─> m1_likes ─────────┐
0001 ─> 0002 ├─> 0003 (nickname) ─┼─> ?   ← head 가 3개
            └─> 0003_categories ─┘
```

## 2. 충돌 1: Git 파일 충돌 (`db.py`)

`git merge origin/choi` 를 실행하자 `db.py` 에서 충돌이 났다.

```
CONFLICT (content): Merge conflict in db.py
```

M1과 M3가 같은 줄(`RESET_SQL`)에 각자 자기 테이블을 추가했기 때문이다.

```
<<<<<<< HEAD
RESET_SQL = "DROP TABLE IF EXISTS comments, posts, categories, users, teams, alembic_version CASCADE"
=======
RESET_SQL = "DROP TABLE IF EXISTS likes, comments, posts, users, teams, alembic_version CASCADE"
>>>>>>> origin/choi
```

**해결:** 두 테이블을 모두 지우도록 합쳤다.

```python
RESET_SQL = "DROP TABLE IF EXISTS likes, comments, posts, categories, users, teams, alembic_version CASCADE"
```

`origin/kmkngchl` 은 파일 충돌 없이 합쳐졌다.

## 3. 충돌 2: Alembic multiple heads

Git 충돌을 해결한 뒤에도 Alembic 에는 head 가 3개 남아 있었다.

```
$ alembic heads
0003_categories (head)
0003 (head)
m1_likes (head)

$ alembic upgrade head
FAILED: Multiple head revisions are present for given argument 'head'; please specify a
specific target revision, '<branchname>@head' to narrow to a specific head, or 'heads' for all heads
```

**원인:** Alembic 은 리비전을 한 줄로 이어 붙이는데, 세 사람이 모두 `0002` 다음을 만들어 줄이 세 갈래로 나뉘었다.
`upgrade head` 는 어느 갈래 끝으로 가야 할지 정할 수 없다.

**해결:** 세 갈래를 하나로 묶는 merge 리비전을 만들었다.

```
$ alembic merge heads -m "merge M1 likes + M3 categories + M5 nickname" --rev-id 0004_merge
```

생성된 `0004_merge_heads.py` 는 스키마를 바꾸지 않고, 부모만 3개 가진다.

```python
revision = '0004_merge'
down_revision = ('0003_categories', '0003', 'm1_likes')

def upgrade() -> None:
    pass
```

```
            ┌─> m1_likes ─────────┐
0001 ─> 0002 ├─> 0003 (nickname) ─┼─> 0004_merge (head)
            └─> 0003_categories ─┘
```

## 4. 확인

```
$ alembic heads
0004_merge (head)

$ alembic upgrade head          # 0003_categories 까지 올라가 있던 DB
Running upgrade 0002 -> m1_likes
Running upgrade 0002 -> 0003
Running upgrade 0003_categories, 0003, m1_likes -> 0004_merge

$ python db.py                  # 빈 DB 에서 처음부터
Running upgrade  -> 0001 ... -> 0004_merge
teams 50 / users 50 / posts 50 / comments 50 / categories 5

$ alembic current
0004_merge (head) (mergepoint)
```

- 테이블: `teams, users, posts, comments, likes, categories` (+ `alembic_version`)
- 새 컬럼: `users.nickname`, `posts.category_id`
- `alembic downgrade 0002` → `alembic upgrade head` 왕복 정상
- `python seed.py` 정상

## 5. 배운 점 / 다음부터

- 같은 부모에서 여러 명이 동시에 마이그레이션을 만들면 multiple heads 는 **반드시** 생긴다. 에러가 아니라 합칠 차례라는 신호다.
- 리비전 ID 를 `0003` 처럼 번호만 쓰면 두 사람이 같은 ID 를 만들 수 있다. 그러면 head 가 갈라지는 게 아니라 Alembic 이 아예 리비전을 못 읽는다. `0003_categories` 처럼 기능 이름을 붙이는 게 안전하다.
- merge 리비전은 한 사람만 만들어서 올리고, 나머지는 `git pull` 후 `alembic upgrade head` 만 하면 된다. 여러 명이 각자 merge 를 만들면 다시 head 가 갈라진다.
- M4(댓글 숨김)가 나중에 올라오면 `down_revision` 을 `0004_merge` 로 하면 충돌 없이 이어진다.
