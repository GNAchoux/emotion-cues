"""파일럿 1단계: 후보 게시판이 이 프로젝트에 맞는지 통계로 점검한다.

원문은 저장하지 않고, 게시판별 통계만 logs/subreddit_check_{날짜}.csv 에 남긴다.
기간을 여러 구간으로 나눠 구간마다 조금씩 가져오므로, 최신 글만 보는 치우침을 줄인다.

실행 예(Windows, 프로젝트 최상위 폴더에서):
    python src/check_subreddits.py
    python src/check_subreddits.py --subs offmychest happy --after 2025-11-01 --before 2026-11-01
"""
import argparse
import csv
import re
import statistics
from datetime import date, datetime, timedelta
from pathlib import Path

from arctic_api import search_posts

ROOT = Path(__file__).resolve().parents[1]

# 후보 게시판(추측). 위기 상황 글이 모이는 게시판(r/SuicideWatch 등)은 넣지 않는다.
DEFAULT_SUBS = [
    # 감정 털어놓기
    "offmychest", "TrueOffMyChest", "Vent", "Anxiety",
    # 일상·자기 기록
    "CasualConversation", "Journaling", "DecidingToBeBetter", "selfimprovement",
    # 긍정
    "happy", "CongratsLikeImFive",
]
FIELDS = ["id", "subreddit", "author", "created_utc", "title", "selftext", "over_18"]

# ── 점검용 정규식 ──
DELETED = re.compile(r"^\s*\[(deleted|removed)\]\s*$", re.I)
WORD = re.compile(r"[A-Za-z']+")
# 1인칭: I, I'm, I've, I'd, I'll, me, my, myself
FIRST_PERSON = re.compile(r"\b(?:I(?:'m|'ve|'d|'ll)?|me|my|myself)\b")
# 신체 표현 미리보기(본 추출기가 아니라 '이 게시판에 신체 표현이 있긴 한가' 확인용)
BODY_PREVIEW = re.compile(
    r"\b(?:chest|stomach|heart|throat|head|hands?|breath(?:e|ing)?)\b"
    r"|\b(?:couldn'?t|can'?t|didn'?t)\s+(?:sleep|eat|breathe|stop\s+crying)\b"
    r"|\b(?:shaking|trembling|nause\w*|tears?|crying|cried|sweat\w*)\b",
    re.I,
)
# 자해·자살 언급(표시용). 내용은 출력하지 않는다.
SELFHARM = re.compile(
    r"\b(?:suicid\w*|kill(?:ing)?\s+myself|end(?:ing)?\s+my\s+life|self[-\s]?harm\w*"
    r"|cut(?:ting)?\s+myself|want(?:ed)?\s+to\s+die)\b",
    re.I,
)


def split_period(after, before, n):
    """기간을 n개 구간으로 나눈 (시작, 끝) 날짜 문자열 목록."""
    start = datetime.strptime(after, "%Y-%m-%d").date()
    end = datetime.strptime(before, "%Y-%m-%d").date()
    step = (end - start) / n
    edges = [start + step * i for i in range(n)] + [end]
    return [(edges[i].isoformat(), edges[i + 1].isoformat()) for i in range(n)]


def summarize(posts):
    """게시글 목록 → 통계 dict. 원문은 반환하지 않는다."""
    n = len(posts)
    texts = []
    for p in posts:
        body = (p.get("selftext") or "").strip()
        if body and not DELETED.match(body):
            texts.append(body)
    lengths = [len(t) for t in texts]
    words = [len(WORD.findall(t)) for t in texts]
    fp = [len(FIRST_PERSON.findall(t)) for t in texts]
    return {
        "n_posts": n,
        "pct_text": round(100 * len(texts) / n, 1) if n else 0,
        "median_chars": int(statistics.median(lengths)) if lengths else 0,
        "pct_200plus": round(100 * sum(l >= 200 for l in lengths) / n, 1) if n else 0,
        "first_person_per100w": round(100 * sum(fp) / sum(words), 1) if sum(words) else 0,
        "pct_body_cue": round(100 * sum(bool(BODY_PREVIEW.search(t)) for t in texts) / n, 1) if n else 0,
        "pct_selfharm": round(100 * sum(bool(SELFHARM.search(t)) for t in texts) / n, 1) if n else 0,
        "pct_nsfw": round(100 * sum(bool(p.get("over_18")) for p in posts) / n, 1) if n else 0,
    }


def main():
    today = date.today()
    ap = argparse.ArgumentParser(description="후보 게시판 적합성 점검")
    ap.add_argument("--subs", nargs="+", default=DEFAULT_SUBS)
    ap.add_argument("--after", default=(today - timedelta(days=365)).isoformat())
    ap.add_argument("--before", default=today.isoformat())
    ap.add_argument("--windows", type=int, default=4, help="기간을 나눌 구간 수")
    ap.add_argument("--per-window", type=int, default=15, help="구간마다 가져올 글 수")
    args = ap.parse_args()

    windows = split_period(args.after, args.before, args.windows)
    out_path = ROOT / "logs" / f"subreddit_check_{today:%Y%m%d}.csv"
    rows = []
    for sub in args.subs:
        print(f"[{sub}] 점검 중...")
        posts = []
        for w_after, w_before in windows:
            got, _ = search_posts(sub, w_after, w_before, limit=args.per_window,
                                  sort="asc", fields=FIELDS)
            posts.extend(got)
        row = {"subreddit": sub, "after": args.after, "before": args.before}
        row.update(summarize(posts))
        rows.append(row)

    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # 화면 출력
    cols = ["subreddit", "n_posts", "pct_text", "median_chars", "pct_200plus",
            "first_person_per100w", "pct_body_cue", "pct_selfharm"]
    print("\n" + " | ".join(cols))
    for r in rows:
        print(" | ".join(str(r[c]) for c in cols))
    print(f"\n저장: {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
