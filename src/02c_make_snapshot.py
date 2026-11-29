"""제출용 데이터 스냅샷을 만든다(D-129, 제출 준비 도구).

- 입력: data/raw/posts_*_{run_id}.jsonl
- 출력(⛔ GitHub에 올리지 않음, 교수님께 압축해 제출): data/snapshot/posts_*_{run_id}.jsonl
  - raw와 줄 수·순서가 같다. lib/privacy.SNAPSHOT_FIELDS의 필드만 남기고, 작성자 이름 대신 author_is_bot만 넣는다.
  - raw는 건드리지 않는다(D-003).

확인: 다 만든 뒤 raw와 스냅샷을 글마다 대조해, 03_clean.py가 쓰는 판정(글 종류, 봇, NSFW)과 제목·본문·시각이
모두 같은지 본다. 하나라도 다르면 오류로 멈춘다. 그래서 `03_clean.py --source snapshot`은 raw로 돌린 것과 같은 결과를 낸다.

실행 예:
    python src/02c_make_snapshot.py --run-ids pilot-20261125 main-20261129
"""
import argparse
import json
from pathlib import Path

from lib.pipeline_log import log_counts
from lib.privacy import SNAPSHOT_FIELDS, is_bot, to_snapshot
from lib.text_preview import post_kind

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SNAP_DIR = ROOT / "data" / "snapshot"
SAME_KEYS = ("id", "subreddit", "created_utc", "title", "selftext", "over_18")


def check_same(raw_p, snap_p):
    """03_clean.py 결과가 같아지려면 같아야 하는 것들을 비교한다. 다르면 이유를 돌려준다."""
    for k in SAME_KEYS:
        if raw_p.get(k) != snap_p.get(k):
            return f"{k} 다름"
    if post_kind(raw_p) != post_kind(snap_p):
        return "글 종류(post_kind) 다름"
    if is_bot(raw_p) != is_bot(snap_p):
        return "봇 판정 다름"
    if any(k.startswith("author") and k != "author_is_bot" for k in snap_p):
        return "작성자 필드가 남아 있음"
    return ""


def main():
    ap = argparse.ArgumentParser(description="제출용 스냅샷(작성자 정보 제거)")
    ap.add_argument("--run-ids", nargs="+", required=True)
    args = ap.parse_args()
    SNAP_DIR.mkdir(parents=True, exist_ok=True)

    for run_id in args.run_ids:
        files = sorted(RAW_DIR.glob(f"posts_*_{run_id}.jsonl"))
        if not files:
            raise SystemExit(f"data/raw/에 run_id '{run_id}'의 파일이 없습니다.")
        n_in = n_out = n_bot = 0
        for path in files:
            out_path = SNAP_DIR / path.name
            with open(path, encoding="utf-8") as f_in, open(out_path, "w", encoding="utf-8", newline="\n") as f_out:
                for line in f_in:
                    raw_p = json.loads(line)
                    snap_p = to_snapshot(raw_p)
                    problem = check_same(raw_p, snap_p)
                    if problem:
                        raise SystemExit(f"[오류] {path.name} id={raw_p.get('id')}: {problem}")
                    f_out.write(json.dumps(snap_p, ensure_ascii=False) + "\n")
                    n_in += 1
                    n_out += 1
                    n_bot += int(snap_p["author_is_bot"])
        print(f"{run_id}: 파일 {len(files)}개, 글 {n_out}개(봇 {n_bot}) → {SNAP_DIR.relative_to(ROOT)}  대조 통과")
        log_counts(run_id=run_id, stage="2c_snapshot", script="02c_make_snapshot.py",
                   input_rows=n_in, output_rows=n_out, drop_reason="필드만 줄임(행 그대로)",
                   params=f"fields={len(SNAPSHOT_FIELDS)}+author_is_bot")


if __name__ == "__main__":
    main()
