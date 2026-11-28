"""파일럿 P1: 수집할 게시판의 글 상태를 통계로 점검한다.

원문은 저장하지 않고, 게시판별 통계만 outputs/checks/subreddit_check_{날짜}.csv 에 남긴다.
기간을 여러 구간으로 나눠 구간마다 조금씩 가져오므로, 최신 글만 보는 치우침을 줄인다.

이 스크립트가 쓰는 정규식(src/lib/text_preview.py)은 "게시판 상태를 대략 보는 용도"의 미리보기다.
5단계의 본 추출기와는 별개이며, 여기 숫자를 정확도로 해석하지 않는다.

실행 예(Windows, 프로젝트 최상위 폴더에서):
    python src/01_check_subreddits.py
    python src/01_check_subreddits.py --subs offmychest needadvice --after 2025-11-01 --before 2026-11-01
"""
import argparse
import csv
import statistics
from datetime import date, datetime, timedelta
from pathlib import Path

from lib.arctic_api import search_posts
from lib.text_preview import (FIRST_PERSON, HEDGE, OTHER_PERSON, SELFHARM, SENT_SPLIT,
                              WORD, post_kind)

ROOT = Path(__file__).resolve().parents[1]

# 확정한 수집 게시판(D-117)
DEFAULT_SUBS = [
    "relationship_advice", "offmychest", "TrueOffMyChest", "needadvice", "socialanxiety",
]
# fields를 지정하지 않는다: is_self, post_hint 등을 fields에 넣으면 API가 오류를 낸다(2026-11-25 확인).


def split_period(after, before, n):
    """기간을 n개 구간으로 나눈 (시작, 끝) 날짜 문자열 목록."""
    start = datetime.strptime(after, "%Y-%m-%d").date()
    end = datetime.strptime(before, "%Y-%m-%d").date()
    step = (end - start) / n
    edges = [start + step * i for i in range(n)] + [end]
    return [(edges[i].isoformat(), edges[i + 1].isoformat()) for i in range(n)]


def pct(part, whole):
    return round(100 * part / whole, 1) if whole else 0.0


def summarize(posts):
    """게시글 목록 → 통계 dict. 원문은 반환하지 않는다."""
    n = len(posts)
    kinds = [post_kind(p) for p in posts]
    texts = [(p.get("selftext") or "").strip() for p, k in zip(posts, kinds) if k == "text"]

    lengths = [len(t) for t in texts]
    n_words = sum(len(WORD.findall(t)) for t in texts)
    n_first = sum(len(FIRST_PERSON.findall(t)) for t in texts)

    # 문장 단위 집계
    sents = [s.strip() for t in texts for s in SENT_SPLIT.split(t) if len(WORD.findall(s)) >= 3]
    other = [s for s in sents if OTHER_PERSON.search(s)]
    no_other = [s for s in sents if not OTHER_PERSON.search(s)]
    hedge_other = sum(bool(HEDGE.search(s)) for s in other)
    hedge_no_other = sum(bool(HEDGE.search(s)) for s in no_other)

    return {
        "n_posts": n,
        "pct_removed": pct(kinds.count("removed"), n),
        "pct_image": pct(kinds.count("image"), n),
        "pct_link": pct(kinds.count("link"), n),
        "pct_text": pct(len(texts), n),
        "median_chars": int(statistics.median(lengths)) if lengths else 0,
        "pct_500plus": pct(sum(l >= 500 for l in lengths), len(texts)),
        "first_person_per100w": round(100 * n_first / n_words, 1) if n_words else 0.0,
        "n_sentences": len(sents),
        "pct_hedge_post": pct(sum(bool(HEDGE.search(t)) for t in texts), len(texts)),
        "pct_hedge_sent": pct(hedge_other + hedge_no_other, len(sents)),
        "pct_other_sent": pct(len(other), len(sents)),
        # D-113 미리보기: 다른 사람을 언급한 문장과 아닌 문장의 추측 단서 비율
        "hedge_in_other_sent": pct(hedge_other, len(other)),
        "hedge_in_no_other_sent": pct(hedge_no_other, len(no_other)),
        # 제목에도 자해 언급이 있을 수 있어(본문이 지워진 글 포함) 제목+본문 전체로 센다.
        "pct_selfharm": pct(sum(bool(SELFHARM.search((p.get("title") or "") + " " + (p.get("selftext") or "")))
                                for p in posts), n),
        "pct_nsfw": pct(sum(bool(p.get("over_18")) for p in posts), n),
    }


def main():
    today = date.today()
    ap = argparse.ArgumentParser(description="수집 게시판 상태 점검(P1)")
    ap.add_argument("--subs", nargs="+", default=DEFAULT_SUBS)
    ap.add_argument("--after", default=(today - timedelta(days=365)).isoformat())
    ap.add_argument("--before", default=(today - timedelta(days=30)).isoformat(),
                    help="기본값은 30일 전: 관리자 삭제가 반영된 글을 보기 위함")
    ap.add_argument("--windows", type=int, default=4, help="기간을 나눌 구간 수")
    ap.add_argument("--per-window", type=int, default=15, help="구간마다 가져올 글 수")
    args = ap.parse_args()

    windows = split_period(args.after, args.before, args.windows)
    out_path = ROOT / "outputs" / "checks" / f"subreddit_check_{today:%Y%m%d}.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for sub in args.subs:
        print(f"[{sub}] 점검 중...")
        posts, errors = [], []
        for w_after, w_before in windows:
            try:
                got, _ = search_posts(sub, w_after, w_before, limit=args.per_window, sort="asc")
                posts.extend(got)
            except RuntimeError as e:
                # 한 구간이 실패해도 나머지 구간과 다른 게시판은 계속 점검한다.
                print(f"  [실패] {w_after}~{w_before}: {e}")
                errors.append(f"{w_after}~{w_before}")
        row = {"subreddit": sub, "after": args.after, "before": args.before}
        row.update(summarize(posts))
        row["failed_windows"] = ";".join(errors)
        rows.append(row)

    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # 화면 출력(핵심 지표만)
    cols = ["subreddit", "n_posts", "pct_removed", "pct_image", "pct_text", "median_chars",
            "pct_hedge_sent", "pct_other_sent", "hedge_in_other_sent", "hedge_in_no_other_sent",
            "pct_selfharm", "failed_windows"]
    print("\n" + " | ".join(cols))
    for r in rows:
        print(" | ".join(str(r[c]) for c in cols))
    print(f"\n저장: {out_path.relative_to(ROOT)}")
    print("참고: 추측 단서·타인 언급은 단순 미리보기 정규식 기준이다(본 추출기 아님).")


if __name__ == "__main__":
    main()
