# 5) 사고 보고서: `0005_comments_party` 마이그레이션 (댓글 전체 덮어쓰기)

> 발견: 2026-12-04 · 브랜치 `kmkngchl` · 커밋 `81f56f0` (16:29:04 push)
> 상태: **`kmkngchl` 브랜치에만 있음, `main`에는 안 들어감** (main = `29e60db`, head `0004_merge`)

## ⚠️ 지금 당장 할 일

- **`kmkngchl` 브랜치를 체크아웃한 상태에서 `alembic upgrade head` 하지 말 것.** 실행하는 순간 내 DB 댓글이 전부 바뀐다.
- `kmkngchl` 을 `main` 에 **merge 하지 말 것.** (merge 되면 팀원 전원이 `upgrade head` 한 번에 같은 사고)
- 이미 실행했는지 확인:
  ```sql
  SELECT version_num FROM alembic_version;                  -- 0005_comments_party 면 실행된 것
  SELECT content, COUNT(*) FROM comments GROUP BY content;  -- 한 문장만 나오면 사고 난 상태
  ```
  ⚠️ downgrade 를 했다면 버전은 `0004_merge` 로 보여도 댓글은 망가져 있을 수 있으니 **두 번째 쿼리로 꼭 확인**.

## 1. 사고 내용

`migrations/versions/0005_comments_party.py` (down_revision = `0004_merge`)

```python
def upgrade() -> None:
    op.get_bind().execute(
        sa.text("UPDATE comments SET content = :content"),   # ← WHERE 없음
        {"content": "2팀 AI들 12월도 파팅합시다"},
    )

def downgrade() -> None:
    pass                                                     # ← 되돌리지 않음
```

| 문제 | 설명 |
|---|---|
| WHERE 없는 UPDATE | 그 DB에 있는 **댓글 전부**가 같은 문장으로 바뀜 |
| downgrade 가 `pass` | 원래 내용을 어디에도 저장하지 않아 **되돌릴 수 없음** |
| downgrade 하면 오히려 숨겨짐 | 버전은 `0004_merge` 로 돌아가 정상처럼 보이지만 데이터는 망가진 그대로 |
| 마이그레이션에 끼워 넣음 | 스키마 변경 흐름에 섞여 있어서 `upgrade head` 하는 **모든 사람의 DB**에 자동으로 퍼짐 |
| "seed.py 로 복구" 안내 | seed.py 는 전체 테이블을 비우고 더미 데이터를 다시 넣는다 → 사용자가 직접 넣은 글·댓글·좋아요까지 **전부 사라짐**. 복구가 아님 |

- 분류: DML(UPDATE) 사고 → **줄 수는 그대로, 내용만** 망가지는 유형 (COUNT 로는 안 보임)

## 2. 재현 결과 (백업으로 만든 임시 DB 에서 실행, 원본 DB 는 건드리지 않음)

| 단계 | alembic 버전 | comments 수 | 서로 다른 내용 수 | 예시 (id 1~3) |
|---|---|---:|---:|---|
| 실행 전 | `0004_merge` | 50 | 7 | 공식 문서도 같이 보시면 좋아요. / 다음 글도 기대할게요! / 혹시 버전이 어떻게 되나요? |
| `upgrade head` 후 | `0005_comments_party` | 50 | **1** | 2팀 AI들 12월도 파팅합시다 (전부) |
| `downgrade 0004_merge` 후 | `0004_merge` | 50 | **1** | 2팀 AI들 12월도 파팅합시다 (**그대로**) |

- 사용한 백업: `team_db_20261204_1618_afd8ce9.dump` (main `afd8ce9` 시점, comments 50 · 마이그레이션 `0004_merge`)
- 확인 후 임시 DB 는 삭제.

## 3. 발견 과정

1. `git fetch --all` 로는 새 커밋이 안 보였음 (출력 없이 받아오지 못함).
2. `git ls-remote origin` 으로 원격을 직접 확인 → `kmkngchl` 이 `81f56f0` 으로 바뀐 것 발견.
3. `git fetch origin` → `git log main..origin/kmkngchl` → `git show 81f56f0` 으로 내용 확인.

> 교훈: 원격 확인은 `git fetch origin` (또는 `git ls-remote origin`) 으로. 직접 보려면:
> ```
> git fetch origin
> git show 81f56f0
> ```
> GitHub: https://github.com/hmk789753-dev/backup_test_AIs/commit/81f56f0

## 4. 이미 실행해 버렸다면 (복구)

1. 망가진 DB 는 지우지 말고 이름만 바꿔 증거로 보관 (`docs/04_백업복구_보고서.md` 7번과 같은 방법).
2. `0005` 실행 **전** 백업(`pg_dump -Fc`)으로 새 DB 에 `pg_restore`.
3. 검증: `alembic_version = 0004_merge`, comments 내용 종류가 1개가 아닌지 확인.
4. 백업 이후에 새로 들어온 글·댓글·좋아요는 백업에 없으므로, 보관한 사고 DB 에서 골라 다시 넣는다.

## 5. 재발 방지

1. **데이터 마이그레이션에는 WHERE 필수** + 실행 전에 같은 WHERE 로 `SELECT COUNT(*)` 해서 몇 줄 바뀌는지 확인.
2. **downgrade 는 진짜로 되돌려야 함**: 바꾸기 전 값을 백업 테이블(예: `comments_backup_0005`)에 저장해 두고 downgrade 에서 복원. 되돌릴 수 없으면 downgrade 에서 `raise` 로 막아서 "되돌린 척" 하지 않게.
3. **`main` 브랜치 보호**: 직접 push 금지, PR + 리뷰 1명 이상 승인 후 merge.
4. **merge 전 체크**: `git diff main...브랜치 -- migrations/` 로 새 마이그레이션에 `UPDATE` / `DELETE` / `DROP` 이 있는지 확인.
5. **upgrade 전 백업**: `pg_dump -Fc` 먼저 하고 `alembic upgrade head`.
