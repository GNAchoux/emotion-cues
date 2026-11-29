"""3단계 정제: raw 게시글 → 정제된 게시글 → 문장 → 절.

결정 사항
- D-140 정제 기준(파일럿으로 정함): 200자 미만 글 제외, 3단어 미만 문장 제외, 비영어 글자 [NON_EN],
  이모지·마크다운 제거, TL;DR·EDIT 문단 제거, 봇 글 제외
- D-141 제목은 라벨링 대상이 아니다. 본문만 문장으로 나누고 제목은 게시글 정보로만 둔다.
- D-138 문장을 절로 나눈다(src/lib/segment.py)
- D-126 파일럿 글에는 is_pilot=1을 붙인다(test 세트에서 뺄 때 쓴다)
- D-003 raw는 읽기만 한다

입력: data/raw/posts_*_{run_id}.jsonl (여러 run_id를 한 번에 넣을 수 있다)
출력(⛔ 원문 포함, 로컬 전용)
- data/interim/posts_clean.csv
- data/processed/sentences.csv
- data/processed/clauses.csv
행 수는 outputs/logs/pipeline_counts.csv에 단계별로 남는다.

실행 예:
    python src/03_clean.py --run-ids pilot-20261125
    python src/03_clean.py --run-ids pilot-20261125 main-20261201
"""
import argparse
import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from lib.clean_text import clean_body, mask
from lib.pipeline_log import log_counts
from lib.privacy import is_bot
from lib.segment import split_clauses, split_sentences
from lib.text_preview import SELFHARM, post_kind

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SNAP_DIR = ROOT / "data" / "snapshot"   # 제출용 스냅샷(D-129). --source snapshot일 때 raw 대신 읽는다
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"

MIN_CHARS = 200          # 정제 후 본문이 이보다 짧으면 글을 뺀다(D-140)
MIN_WORDS = 3            # 단어가 이보다 적은 문장은 뺀다(D-140)


def text_hash(text):
    """내용 지문(10자리). 정제·분리 규칙이 바뀌어 같은 ID의 내용이 달라졌는지 확인하는 데 쓴다."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def load_raw(run_ids, src_dir=RAW_DIR):
    """여러 run_id의 raw를 읽어 id 기준으로 한 번씩만 남긴다. 파일럿에 한 번이라도 나온 글은 is_pilot=1."""
    rows, n_lines, pilot_ids = {}, 0, set()
    for run_id in run_ids:
        # 파일 이름을 대소문자 구분 없이 정렬한다. Windows는 원래 이렇게 정렬하고 Linux·Mac은 대문자를 앞에 둬서,
        # 본문이 같은 중복 글 중 어느 쪽을 남길지가 운영체제마다 달라졌다(2026-11-29 확인). 지금 Windows 결과에 맞춘다.
        files = sorted(src_dir.glob(f"posts_*_{run_id}.jsonl"), key=lambda q: q.name.lower())
        if not files:
            raise SystemExit(f"{src_dir.relative_to(ROOT)}/에 run_id '{run_id}'의 파일이 없습니다.")
        for path in files:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    n_lines += 1
                    p = json.loads(line)
                    if run_id.startswith("pilot-"):
                        pilot_ids.add(p["id"])
                    rows.setdefault(p["id"], (run_id, p))
    return rows, n_lines, pilot_ids


def write_csv(path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description="정제·문장 분리·절 분리(3단계)")
    ap.add_argument("--run-ids", nargs="+", required=True)
    ap.add_argument("--source", choices=["raw", "snapshot"], default="raw",
                    help="raw(기본) 또는 제출용 스냅샷(data/snapshot, 작성자 정보 없음). 결과는 같다(D-129)")
    args = ap.parse_args()
    run_tag = "+".join(args.run_ids)

    def log(stage, n_in, n_out, reason="", expands=False):
        log_counts(run_id=run_tag, stage=stage, script="03_clean.py", input_rows=n_in,
                   output_rows=n_out, drop_reason=reason, expands=expands,
                   params=f"min_chars={MIN_CHARS}; min_words={MIN_WORDS}")

    # 1) 읽기와 중복 제거
    raw, n_lines, pilot_ids = load_raw(args.run_ids, SNAP_DIR if args.source == "snapshot" else RAW_DIR)
    log("3_load_dedup", n_lines, len(raw), f"dup {n_lines - len(raw)}")

    # 2) 글 단위 거르기
    posts, drops = [], {"nontext": 0, "bot": 0, "nsfw": 0, "short": 0, "dup_text": 0}
    seen_text, n_tldr_edit = set(), 0
    for pid, (run_id, p) in raw.items():
        if post_kind(p) != "text":
            drops["nontext"] += 1
            continue
        if is_bot(p):
            drops["bot"] += 1
            continue
        if p.get("over_18"):
            drops["nsfw"] += 1
            continue
        body, removed = clean_body(p.get("selftext"))
        n_tldr_edit += removed
        if len(body) < MIN_CHARS:
            drops["short"] += 1
            continue
        if body in seen_text:
            drops["dup_text"] += 1
            continue
        seen_text.add(body)
        raw_all = (p.get("title") or "") + " " + (p.get("selftext") or "")
        posts.append({
            "post_id": pid,
            "run_id": run_id,
            "is_pilot": int(pid in pilot_ids),
            "subreddit": p["subreddit"],
            "created_at": datetime.fromtimestamp(int(p["created_utc"]), tz=timezone.utc)
                                  .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "title_masked": mask((p.get("title") or "").strip()),
            "text_clean": body,
            "n_chars": len(body),
            "flag_selfharm": int(bool(SELFHARM.search(raw_all))),
        })
    reason = "; ".join(f"{k} {v}" for k, v in drops.items()) + f" (TL;DR·EDIT 문단 {n_tldr_edit}개 삭제)"
    log("3_filter_posts", len(raw), len(posts), reason)

    # 3) 문장 나누기
    sentences, n_short, n_non_en = [], 0, 0
    for post in posts:
        sents, short, non_en = split_sentences(post["text_clean"], min_words=MIN_WORDS)
        n_short += short
        n_non_en += non_en
        for k, s in enumerate(sents):
            sentences.append({
                "sentence_id": f"{post['post_id']}_{k:03d}",
                "post_id": post["post_id"],
                "sent_idx": k,
                "text": s,
                "sentence_hash": text_hash(s),
                "n_words": len(s.split()),
                "is_pilot": post["is_pilot"],
                "subreddit": post["subreddit"],
                "flag_selfharm": post["flag_selfharm"],
            })
    log("3_split_sentences", len(posts), len(sentences),
        f"버린 조각: 짧음 {n_short}, 비영어 {n_non_en}", expands=True)

    # 4) 절 나누기
    clauses = []
    for s in sentences:
        for k, c in enumerate(split_clauses(s["text"])):
            clauses.append({
                "clause_id": f"{s['sentence_id']}_c{k}",
                "sentence_id": s["sentence_id"],
                "post_id": s["post_id"],
                "clause_idx": k,
                "text": c,
                "clause_hash": text_hash(c),
                "n_words": len(c.split()),
                "is_pilot": s["is_pilot"],
                "subreddit": s["subreddit"],
            })
    log("3_split_clauses", len(sentences), len(clauses), expands=True)

    write_csv(INTERIM / "posts_clean.csv", list(posts[0].keys()), posts)
    write_csv(PROCESSED / "sentences.csv", list(sentences[0].keys()), sentences)
    write_csv(PROCESSED / "clauses.csv", list(clauses[0].keys()), clauses)

    # 게시판별 요약
    by = {}
    for s in sentences:
        by.setdefault(s["subreddit"], [0, 0])[0] += 1
    for c in clauses:
        by[c["subreddit"]][1] += 1
    print(f"글 {len(raw)} → 정제 후 {len(posts)} (빠진 글: {reason})")
    print(f"문장 {len(sentences)}개, 절 {len(clauses)}개")
    for sub in sorted(by):
        print(f"  {sub}: 문장 {by[sub][0]}, 절 {by[sub][1]}")
    print("저장: data/interim/posts_clean.csv, data/processed/sentences.csv, data/processed/clauses.csv (로컬 전용)")


if __name__ == "__main__":
    main()
