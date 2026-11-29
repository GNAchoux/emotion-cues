"""제출용 스냅샷의 개인정보 처리 규칙(D-129).

- raw에서 남길 필드(SNAPSHOT_FIELDS)와 봇 판정(is_bot)을 한곳에 둔다.
- 02c_make_snapshot.py(스냅샷 만들기)와 03_clean.py(봇 거르기)가 같은 규칙을 쓰도록 하기 위함이다.
"""
import re

# 봇 계정 이름 패턴. 원래 03_clean.py에 있던 것을 옮겼다(동작 같음).
BOT_AUTHOR = re.compile(r"^(?:AutoModerator|.*bot)$", re.I)

# 스냅샷에 남길 필드. 03_clean.py와 lib/text_preview.post_kind()가 읽는 필드만 남긴다.
# 작성자 관련 필드(author, author_fullname, author_flair_* 등)는 넣지 않는다.
SNAPSHOT_FIELDS = (
    "id", "subreddit", "created_utc", "title", "selftext", "over_18",
    "is_self", "removed_by_category", "is_gallery", "post_hint", "url",
)


def is_bot(p):
    """봇이 쓴 글인지. 스냅샷 글은 author_is_bot을, raw 글은 author 이름을 본다."""
    if "author_is_bot" in p:
        return bool(p["author_is_bot"])
    return bool(BOT_AUTHOR.match(p.get("author") or ""))


def to_snapshot(p):
    """raw 글 하나를 스냅샷 글로 바꾼다. raw에 없던 필드는 만들지 않는다."""
    out = {k: p[k] for k in SNAPSHOT_FIELDS if k in p}
    out["author_is_bot"] = bool(BOT_AUTHOR.match(p.get("author") or ""))
    return out


if __name__ == "__main__":
    raw = {"id": "a1", "author": "AutoModerator", "author_fullname": "t2_x", "selftext": "hi", "score": 3}
    snap = to_snapshot(raw)
    print(snap)
    assert "author" not in snap and "author_fullname" not in snap
    assert is_bot(raw) == is_bot(snap) is True
    print("ok")
