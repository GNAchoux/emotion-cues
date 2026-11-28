"""파일럿 P4: 직접 읽을 샘플을 만든다(파일럿 전용 도구).

- 입력: data/raw/posts_*_{run_id}.jsonl (기본 run_id = pilot-20261125)
- 출력(⛔ 로컬 전용, GitHub에 올라가지 않음)
  - data/interim/pilot_reading_sample.md : 읽기용 파일(게시판 이름을 가림)
  - data/interim/pilot_reading_key.csv   : 읽기 번호 ↔ 게시글 id·게시판 대응표(다 읽은 뒤에 열어 본다)

고르는 방법
- 본문이 있는 글만 쓴다(지워진 글·이미지·링크 제외).
- 게시판마다 최대 8개씩 고르고(글이 적은 게시판은 있는 만큼), 모자란 수는 남은 글에서 무작위로 채운다.
  한 게시판 글이 샘플을 차지하지 않게 하기 위함이다.
- 시드를 고정해 몇 번을 돌려도 같은 샘플이 나온다.

가리는 것
- 게시판 이름: 어느 게시판 글인지 알면 내용을 미리 짐작하게 된다. 본문 속 r/게시판 언급도 [SUB]로 바꾼다.
- 사용자명(u/…)·링크·이메일: [USER]·[URL]·[EMAIL]로 바꾼다(3단계 정제의 미리보기).

자해·자살 언급 글은 빼지 않고, 글 위에 경고를 붙이고 머리말에 번호를 모아 둔다(D-134).
추측 단서는 일부러 표시하지 않는다. 표시가 있으면 읽는 사람이 그쪽으로 끌려가기 때문이다.

실행 예:
    python src/02b_make_reading_sample.py
    python src/02b_make_reading_sample.py --run-id pilot-20261125 --n 40 --per-board 8
"""
import argparse
import csv
import json
import random
import re
from datetime import datetime, timezone
from pathlib import Path

from lib.pipeline_log import log_counts
from lib.text_preview import SELFHARM, post_kind, split_sentences

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "interim"
SEED = 20261125

# ── 마스킹(미리보기). 순서가 중요: 이메일 → 링크 → u/ → r/ ──
MASKS = [
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[EMAIL]"),
    (re.compile(r"https?://\S+|www\.\S+"), "[URL]"),
    (re.compile(r"(?<![\w/])/?u/[A-Za-z0-9_-]{3,20}\b"), "[USER]"),
    (re.compile(r"(?<![\w/])/?r/[A-Za-z0-9_]{2,21}\b", re.I), "[SUB]"),
]


def mask(text):
    for pattern, token in MASKS:
        text = pattern.sub(token, text)
    return text


def load_text_posts(run_id):
    """run_id의 raw 파일에서 본문이 있는 글만 읽는다. 같은 id는 한 번만."""
    posts, seen = [], set()
    files = sorted(RAW_DIR.glob(f"posts_*_{run_id}.jsonl"))
    if not files:
        raise SystemExit(f"data/raw/에 run_id '{run_id}'의 파일이 없습니다.")
    for path in files:
        with open(path, encoding="utf-8") as f:
            for line in f:
                p = json.loads(line)
                if p.get("id") in seen or post_kind(p) != "text":
                    continue
                seen.add(p["id"])
                posts.append(p)
    return posts


def pick(posts, n, per_board, rng):
    """게시판마다 최대 per_board개, 모자라면 나머지에서 무작위로 채워 n개를 고른다."""
    by_board = {}
    for p in posts:
        by_board.setdefault(p["subreddit"], []).append(p)
    chosen, rest = [], []
    for board in sorted(by_board):
        group = sorted(by_board[board], key=lambda p: p["id"])
        rng.shuffle(group)
        chosen += group[:per_board]
        rest += group[per_board:]
    rng.shuffle(rest)
    chosen += rest[:max(0, n - len(chosen))]
    rng.shuffle(chosen)  # 읽는 순서에서 게시판이 드러나지 않게 섞는다
    return chosen[:n]


def is_flagged(p):
    return bool(SELFHARM.search((p.get("title") or "") + " " + (p.get("selftext") or "")))


def render(samples):
    """읽기용 마크다운을 만든다."""
    flagged = [i for i, p in enumerate(samples, 1) if is_flagged(p)]
    lines = [
        "# 파일럿 읽기 샘플",
        "",
        f"- 글 {len(samples)}개, 게시판 이름은 가렸다. 다 읽은 뒤 `pilot_reading_key.csv`에서 확인할 수 있다.",
        "- ⛔ 원문이 들어 있는 로컬 전용 파일이다. 복사해서 다른 곳에 올리지 않는다.",
        "- 메모는 `docs/notes/pilot_notes.md`에 **자기 말로** 적는다(원문을 그대로 옮기지 않는다).",
        "- 각 글 아래 \"문장 분리 미리보기\"를 펼치면, 지금 정규식이 문장을 어떻게 자르는지 볼 수 있다.",
    ]
    if flagged:
        ids = ", ".join(f"R{i:02d}" for i in flagged)
        lines.append(f"- ⚠ 자해·자살 언급이 있는 글: {ids} (글 위에도 표시했다. 원하지 않으면 건너뛰어도 된다)")
    lines += ["", "---", ""]

    for i, p in enumerate(samples, 1):
        title = mask((p.get("title") or "").strip())
        body = mask((p.get("selftext") or "").strip())
        sents = split_sentences(body)
        written = datetime.fromtimestamp(int(p["created_utc"]), tz=timezone.utc).strftime("%Y-%m")
        lines.append(f"## R{i:02d}. {title}")
        lines.append("")
        if i in flagged:
            lines += ["> ⚠ 이 글에는 자해·자살 언급이 있다.", ""]
        lines.append(f"*작성 {written} · 본문 {len(body):,}자 · 미리보기 기준 {len(sents)}문장*")
        lines.append("")
        lines.append(body)
        lines.append("")
        lines.append(f"<details><summary>문장 분리 미리보기 ({len(sents)}문장)</summary>")
        lines.append("")
        lines += [f"{k}. {s}" for k, s in enumerate(sents, 1)]
        lines += ["", "</details>", "", "---", ""]
    return "\n".join(lines), flagged


def main():
    ap = argparse.ArgumentParser(description="파일럿 읽기 샘플 만들기(P4)")
    ap.add_argument("--run-id", default="pilot-20261125")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--per-board", type=int, default=8)
    args = ap.parse_args()

    posts = load_text_posts(args.run_id)
    samples = pick(posts, args.n, args.per_board, random.Random(SEED))
    text, flagged = render(samples)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "pilot_reading_sample.md").write_text(text, encoding="utf-8")
    with open(OUT_DIR / "pilot_reading_key.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["reading_id", "post_id", "subreddit", "flag_selfharm"])
        for i, p in enumerate(samples, 1):
            w.writerow([f"R{i:02d}", p["id"], p["subreddit"], i in flagged])

    counts = {}
    for p in samples:
        counts[p["subreddit"]] = counts.get(p["subreddit"], 0) + 1
    log_counts(run_id=args.run_id, stage="2b_reading_sample", script="02b_make_reading_sample.py",
               input_rows=len(posts), output_rows=len(samples),
               drop_reason=f"not_sampled {len(posts) - len(samples)}",
               params=f"n={args.n}; per_board={args.per_board}; seed={SEED}")

    print(f"본문 있는 글 {len(posts)}개 중 {len(samples)}개를 골랐다.")
    print("게시판별:", ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    print(f"자해·자살 언급 표시: {len(flagged)}개")
    print("저장: data/interim/pilot_reading_sample.md, data/interim/pilot_reading_key.csv (로컬 전용)")


if __name__ == "__main__":
    main()
