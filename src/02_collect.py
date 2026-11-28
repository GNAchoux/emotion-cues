"""수집(P2 파일럿, 4단계 본 수집): 게시판마다 목표 문장 수에 도달할 때까지 글을 모은다.

결정 사항
- D-117 대상 게시판 5곳 / D-124 게시판별 목표 문장 수를 같게(요청 수는 자동 조정)
- D-125 NSFW 글은 요청 단계에서 제외(over_18=false) / D-003 raw는 API 응답 그대로 저장
- D-126 파일럿 테스트(run_id=pilot-…)와 본 수집(run_id=main-…)을 구분

동작
1. 기간을 주 단위 구간으로 나누고, 고정된 시드로 구간 순서를 섞는다(특정 시기에 몰리지 않게).
2. 구간마다 k개씩 요청한다. k는 P1에서 잰 "요청 1개당 문장 수"로 미리 계산한다.
3. 게시판의 추정 문장 수가 목표에 닿으면 그 게시판은 멈춘다.
4. 1회차(각 구간의 앞쪽 글, sort=asc)로 모자라면 2회차(각 구간의 뒤쪽 글, sort=desc)를 돈다.

문장 수와 추측 단서는 src/lib/text_preview.py의 미리보기 정규식으로 센 "추정치"다.

실행 예(Windows, 프로젝트 최상위 폴더):
    python src/02_collect.py --run-id pilot-20261126 --target 150
    python src/02_collect.py --run-id main-20261127 --target 900
"""
import argparse
import csv
import json
import math
import random
from datetime import date, datetime, timedelta
from pathlib import Path

from lib.arctic_api import search_posts
from lib.pipeline_log import log_counts
from lib.text_preview import HEDGE, post_kind, split_sentences

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
LOG_DIR = ROOT / "outputs" / "logs"

# 대상 게시판(D-117). 01_check_subreddits.py의 DEFAULT_SUBS와 같다.
DEFAULT_SUBS = ["relationship_advice", "offmychest", "TrueOffMyChest", "needadvice", "socialanxiety"]

# 파일럿 P2(D-132, NSFW 제외 후)에서 잰 "요청 1개당 문장 수".
# 구간마다 몇 개를 요청할지(k) 정하는 데만 쓴다. P1 값(D-120)보다 낮다.
YIELD_PER_REQUEST = {
    "relationship_advice": 9.2,
    "offmychest": 15.0,
    "TrueOffMyChest": 10.1,
    "needadvice": 5.7,
    "socialanxiety": 5.4,
}
EXTRA_PARAMS = {"over_18": "false"}  # D-125
SEED = 20261125


def week_windows(after, before):
    """기간을 7일 단위 (시작, 끝) 날짜 문자열 목록으로 나눈다. 마지막 구간은 짧을 수 있다."""
    start = datetime.strptime(after, "%Y-%m-%d").date()
    end = datetime.strptime(before, "%Y-%m-%d").date()
    out = []
    while start < end:
        nxt = min(start + timedelta(days=7), end)
        out.append((start.isoformat(), nxt.isoformat()))
        start = nxt
    return out


def count_sentences(post):
    """본문이 있는 글이면 (문장 수, 추측 단서 문장 수), 아니면 (0, 0)."""
    if post_kind(post) != "text":
        return 0, 0
    sents = split_sentences((post.get("selftext") or "").strip())
    return len(sents), sum(bool(HEDGE.search(s)) for s in sents)


def per_window_k(sub, target, n_windows, margin=1.2):
    """목표 문장 수를 채우려면 구간마다 몇 개를 요청해야 하는지 계산한다(최소 1, 최대 100)."""
    expected_posts = target / YIELD_PER_REQUEST.get(sub, 5.0) * margin
    return max(1, min(100, math.ceil(expected_posts / n_windows)))


def collect_board(sub, windows, target, run_id, manifest_rows, rng):
    raw_path = RAW_DIR / f"posts_{sub}_{run_id}.jsonl"
    if raw_path.exists():
        raise FileExistsError(f"{raw_path.name}이 이미 있습니다. raw는 덮어쓰지 않습니다(D-003). run_id를 바꾸세요.")

    order = windows[:]
    rng.shuffle(order)
    k = per_window_k(sub, target, len(order))
    seen, requested, received = set(), 0, 0
    n_text = n_sent = n_hedge = 0

    with open(raw_path, "w", encoding="utf-8") as f:
        for sort in ("asc", "desc"):
            for w_after, w_before in order:
                if n_sent >= target:
                    break
                posts, url = search_posts(sub, w_after, w_before, limit=k, sort=sort, extra=EXTRA_PARAMS)
                requested += k
                received += len(posts)
                new = 0
                for p in posts:
                    f.write(json.dumps(p, ensure_ascii=False) + "\n")  # 받은 그대로 저장
                    pid = p.get("id")
                    if pid in seen:
                        continue
                    seen.add(pid)
                    new += 1
                    s, h = count_sentences(p)
                    if s:
                        n_text += 1
                        n_sent += s
                        n_hedge += h
                manifest_rows.append({
                    "run_id": run_id, "subreddit": sub, "pass": sort,
                    "window_after": w_after, "window_before": w_before,
                    "limit": k, "received": len(posts), "new_unique": new,
                    "request_url": url,
                    "requested_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                })
            if n_sent >= target:
                break
            print(f"  [{sub}] 1회차 후 {n_sent}/{target}문장 → 2회차(desc) 진행")

    summary = {
        "run_id": run_id, "subreddit": sub, "target_sentences": target, "k_per_window": k,
        "requested": requested, "received": received, "unique_posts": len(seen),
        "text_posts": n_text, "est_sentences": n_sent, "est_hedge_sentences": n_hedge,
        "reached_target": n_sent >= target,
    }
    log_counts(run_id=run_id, stage=f"1_collect_posts_{sub}", script="02_collect.py",
               input_rows=requested, output_rows=len(seen),
               drop_reason=f"api_short {requested - received}; dup {received - len(seen)}",
               params=f"target={target}; k={k}; over_18=false; windows={len(windows)}")
    return summary


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    today = date.today()
    ap = argparse.ArgumentParser(description="게시판별 목표 문장 수만큼 수집")
    ap.add_argument("--run-id", required=True, help="pilot-YYYYMMDD 또는 main-YYYYMMDD (D-126)")
    ap.add_argument("--target", type=int, default=900, help="게시판당 목표 문장 수(D-124)")
    ap.add_argument("--subs", nargs="+", default=DEFAULT_SUBS)
    ap.add_argument("--after", default=(today - timedelta(days=365)).isoformat())
    ap.add_argument("--before", default=(today - timedelta(days=30)).isoformat())
    args = ap.parse_args()

    if not args.run_id.startswith(("pilot-", "main-")):
        raise SystemExit("run_id는 pilot- 또는 main-으로 시작해야 합니다(D-126).")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    existing = [sub for sub in args.subs if (RAW_DIR / f"posts_{sub}_{args.run_id}.jsonl").exists()]
    if existing:
        raise SystemExit(f"run_id '{args.run_id}'의 raw 파일이 이미 있습니다({', '.join(existing)}). "
                         "raw는 덮어쓰지 않습니다(D-003). 새 run_id를 쓰세요.")
    windows = week_windows(args.after, args.before)
    rng = random.Random(SEED)
    manifest_rows, summaries = [], []
    print(f"기간 {args.after}~{args.before}, 주 단위 구간 {len(windows)}개, 게시판당 목표 {args.target}문장")

    for sub in args.subs:
        print(f"[{sub}] 수집 중...")
        summaries.append(collect_board(sub, windows, args.target, args.run_id, manifest_rows, rng))

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    write_csv(LOG_DIR / f"collect_manifest_{args.run_id}.csv", manifest_rows)
    write_csv(LOG_DIR / f"collect_summary_{args.run_id}.csv", summaries)

    cols = ["subreddit", "requested", "unique_posts", "text_posts", "est_sentences",
            "est_hedge_sentences", "reached_target"]
    print("\n" + " | ".join(cols))
    for r in summaries:
        print(" | ".join(str(r[c]) for c in cols))
    tot_s = sum(r["est_sentences"] for r in summaries)
    tot_h = sum(r["est_hedge_sentences"] for r in summaries)
    print(f"\n합계: 추정 문장 {tot_s}, 추측 단서 문장 {tot_h}, 그 밖의 문장 {tot_s - tot_h}")
    print(f"저장: data/raw/posts_*_{args.run_id}.jsonl, outputs/logs/collect_manifest_{args.run_id}.csv, "
          f"outputs/logs/collect_summary_{args.run_id}.csv")
    print("참고: 문장·추측 단서 수는 미리보기 정규식 기준 추정치다(D-123).")


if __name__ == "__main__":
    main()
