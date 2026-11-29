"""3단계 라벨링 시트 만들기: 정답 세트용 문장을 고르고, 절 단위 라벨링 시트를 만든다.

결정 사항
- D-138 라벨은 절 단위, dev 200문장 / test 100문장
- D-126 test에는 파일럿 글을 넣지 않는다(is_pilot=0인 문장만)
- dev와 test는 겹치지 않는다. 어떤 문장이 어디에 배정됐는지는 annotations/splits.csv(ID만, 커밋 가능)에 남긴다.
- 게시판마다 같은 수의 문장을 고른다(D-124와 같은 이유)

출력
- annotations/splits.csv : sentence_id, sentence_hash, split (✅ 커밋 가능)
  sentence_hash는 정제 규칙이 바뀌어 같은 ID의 문장 내용이 달라졌는지 확인하는 지문이다.
- data/interim/label_sheet_{split}_{annotator}.csv : 라벨링 시트(⛔ 원문 포함, 로컬 전용)
  Excel에서 바로 열리도록 UTF-8(BOM)로 저장한다.

시트에서 채울 칸: label, target, bad_split, note (값은 docs/labeling_guide.md §5)
다 채운 뒤에는 03c_export_labels.py로 원문 없이 ID와 라벨만 annotations/로 내보낸다.

dev 줄이기(D-144): --resize N
- 이미 라벨을 단 문장은 그대로 두고, 게시판마다 같은 수가 되도록 기존 dev 문장에서 채워 N문장으로 줄인다.
- 기존 시트는 지우지 않고 label_sheet_dev_A.before_resize.csv로 이름을 바꿔 둔다.
- 라벨은 clause_id와 clause_hash가 같은 절에만 옮겨 붙인다.

제안 라벨 채우기(D-144): --suggestions 파일
- 빈 줄에 다른 라벨러(예: Claude)의 제안을 suggested_label / suggested_target 칸과 label / target 칸에 함께 넣는다.
- 사람이 확인한 줄에만 checked=1을 적는다. 03c는 checked가 없는 제안 줄을 정답으로 내보내지 않는다.
- dev에서만 쓸 수 있다. test에는 제안 라벨을 넣지 않는다(평가가 제안자와의 일치도가 되므로).

실행 예:
    python src/03b_make_label_sheet.py --split dev --annotator A
    python src/03b_make_label_sheet.py --split dev --annotator A --resize 100 --suggestions annotations/suggestions_dev_claude.csv
    python src/03b_make_label_sheet.py --split test --annotator A
    python src/03b_make_label_sheet.py --split test --annotator B
"""
import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path

from lib.pipeline_log import log_counts

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
INTERIM = ROOT / "data" / "interim"
ANNOT = ROOT / "annotations"
SPLITS = ANNOT / "splits.csv"
SIZES = {"dev": 200, "test": 100}
SEED = 20261129
SHEET_COLS = ["row", "clause_id", "clause_hash", "sentence_id", "flag_selfharm", "prev_sentence", "sentence", "clause",
              "suggested_by", "suggested_label", "suggested_target",
              "label", "target", "bad_split", "checked", "note"]


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_splits():
    return {r["sentence_id"]: r for r in read_csv(SPLITS)} if SPLITS.exists() else {}


def pick_sentences(sentences, split, n, assigned):
    """게시판마다 같은 수만큼, 아직 배정되지 않은 문장에서 고른다."""
    pool = [s for s in sentences if s["sentence_id"] not in assigned]
    if split == "test":
        pool = [s for s in pool if s["is_pilot"] == "0"]   # D-126
    by_board = defaultdict(list)
    for s in pool:
        by_board[s["subreddit"]].append(s)
    boards = sorted(by_board)
    if not boards:
        raise SystemExit(f"{split}에 쓸 수 있는 문장이 없습니다. test는 본 수집(main-…) 데이터가 필요합니다.")
    rng = random.Random(f"{SEED}-{split}")
    per_board, extra = divmod(n, len(boards))
    chosen = []
    for i, board in enumerate(boards):
        group = sorted(by_board[board], key=lambda s: s["sentence_id"])
        rng.shuffle(group)
        want = per_board + (1 if i < extra else 0)
        if len(group) < want:
            raise SystemExit(f"{board}에 남은 문장이 {len(group)}개뿐이라 {want}개를 고를 수 없습니다.")
        chosen += group[:want]
    return chosen


def write_splits(splits):
    ANNOT.mkdir(parents=True, exist_ok=True)
    with open(SPLITS, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["sentence_id", "sentence_hash", "split"])
        w.writeheader()
        for sid in sorted(splits):
            w.writerow(splits[sid])


def resize_dev(sheet_path, current_dev, sent_by_id, n):
    """라벨 단 문장은 유지하고, 게시판마다 같은 수가 되도록 기존 dev에서 채워 n문장을 고른다.
    반환: (고른 sentence_id 집합, {(clause_id, clause_hash): 옮길 라벨 칸})"""
    if not sheet_path.exists():
        raise SystemExit(f"{sheet_path.name}이 없어 줄일 수 없습니다.")
    with open(sheet_path, encoding="utf-8-sig") as f:
        old = list(csv.DictReader(f))
    carried, labeled = {}, set()
    for r in old:
        if (r.get("label") or "").strip():
            carried[(r["clause_id"], r["clause_hash"])] = {
                k: r.get(k, "") for k in ("label", "target", "bad_split", "note")}
            labeled.add(r["sentence_id"])
    by_board = defaultdict(list)
    for sid in current_dev:
        by_board[sent_by_id[sid]["subreddit"]].append(sid)
    boards = sorted(by_board)
    per_board, extra = divmod(n, len(boards))
    rng = random.Random(f"{SEED}-resize")
    chosen = set()
    for i, board in enumerate(boards):
        want = per_board + (1 if i < extra else 0)
        keep = sorted(s for s in by_board[board] if s in labeled)
        rest = sorted(s for s in by_board[board] if s not in labeled)
        rng.shuffle(rest)
        if len(keep) > want:
            print(f"[알림] {board}는 이미 라벨 단 문장이 {len(keep)}개라 {want}개보다 많습니다. 모두 남깁니다.")
        chosen.update(keep + rest[:max(0, want - len(keep))])
    return chosen, carried


def load_suggestions(path):
    with open(path, encoding="utf-8") as f:
        return {(r["clause_id"], r["clause_hash"]): {"by": r.get("suggested_by", "claude"),
                                                      "label": r["label"], "target": r.get("target", "")}
                for r in csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser(description="정답 세트 라벨링 시트 만들기")
    ap.add_argument("--split", choices=["dev", "test"], required=True)
    ap.add_argument("--annotator", default="A", help="A(본인) 또는 B(두 번째 라벨러)")
    ap.add_argument("--resize", type=int, help="dev를 이 문장 수로 줄인다(이미 라벨 단 문장은 유지)")
    ap.add_argument("--suggestions", help="제안 라벨 CSV(clause_id, clause_hash, label, target). dev 전용")
    args = ap.parse_args()
    if (args.resize or args.suggestions) and args.split != "dev":
        raise SystemExit("--resize와 --suggestions는 dev에서만 쓸 수 있습니다(D-144).")

    sentences = read_csv(PROCESSED / "sentences.csv")
    clauses = read_csv(PROCESSED / "clauses.csv")
    splits = load_splits()

    sent_by_id = {s["sentence_id"]: s for s in sentences}
    suggestions = load_suggestions(args.suggestions) if args.suggestions else {}
    already = [sid for sid, r in splits.items() if r["split"] == args.split]
    stale = [sid for sid in already if sid not in sent_by_id or sent_by_id[sid]["sentence_hash"] != splits[sid]["sentence_hash"]]
    if stale:
        raise SystemExit(f"{args.split}에 배정된 문장 중 {len(stale)}개의 내용이 바뀌었습니다(정제 규칙 변경). "
                         "라벨이 엉뚱한 문장에 붙지 않도록 멈춥니다. 예: " + ", ".join(stale[:5]))
    out = INTERIM / f"label_sheet_{args.split}_{args.annotator}.csv"
    carried = {}
    if args.resize:
        chosen_ids, carried = resize_dev(out, already, sent_by_id, args.resize)
        for sid in list(splits):
            if splits[sid]["split"] == "dev" and sid not in chosen_ids:
                del splits[sid]          # 빠진 dev 문장은 배정을 지운다(파일럿 글이라 test로 가지 않음)
        write_splits(splits)
        backup = out.with_name(out.stem + ".before_resize.csv")
        if backup.exists():
            raise SystemExit(f"{backup.name}이 이미 있습니다. 한 번 줄인 뒤 다시 줄이려면 백업 파일을 먼저 옮기세요.")
        out.rename(backup)
        print(f"기존 시트를 {backup.name}으로 보관했습니다.")
    elif already:
        print(f"{args.split} 배정이 이미 있어 그대로 씁니다({len(already)}문장).")
        chosen_ids = set(already)
    else:
        chosen = pick_sentences(sentences, args.split, SIZES[args.split], set(splits))
        chosen_ids = {s["sentence_id"] for s in chosen}
        for s in chosen:
            splits[s["sentence_id"]] = {"sentence_id": s["sentence_id"], "sentence_hash": s["sentence_hash"],
                                         "split": args.split}
        write_splits(splits)

    prev_text = {}
    for s in sentences:
        idx = int(s["sent_idx"])
        prev_id = f"{s['post_id']}_{idx - 1:03d}"
        prev_text[s["sentence_id"]] = sent_by_id[prev_id]["text"] if prev_id in sent_by_id else ""

    # 같은 글의 문장끼리 모이도록 정렬해서, 읽는 흐름이 끊기지 않게 한다.
    rows = []
    for c in sorted((c for c in clauses if c["sentence_id"] in chosen_ids),
                    key=lambda c: (c["post_id"], c["sentence_id"], int(c["clause_idx"]))):
        s = sent_by_id[c["sentence_id"]]
        first = c["clause_idx"] == "0"
        rows.append({
            "row": len(rows) + 1,
            "clause_id": c["clause_id"],
            "clause_hash": c["clause_hash"],
            "sentence_id": c["sentence_id"],
            "flag_selfharm": s["flag_selfharm"],
            "prev_sentence": prev_text[c["sentence_id"]] if first else "",
            "sentence": s["text"] if first else "",
            "clause": c["text"],
            "suggested_by": "", "suggested_label": "", "suggested_target": "",
            "label": "", "target": "", "bad_split": "", "checked": "", "note": "",
        })
        key = (c["clause_id"], c["clause_hash"])
        if key in carried:                      # 사람이 이미 단 라벨
            rows[-1].update(carried[key])
        elif key in suggestions:                # 제안 라벨(사람 확인 전)
            sug = suggestions[key]
            rows[-1].update({"suggested_by": sug["by"], "suggested_label": sug["label"],
                             "suggested_target": sug["target"], "label": sug["label"], "target": sug["target"]})

    if out.exists():
        raise SystemExit(f"{out.name}이 이미 있습니다. 라벨을 덮어쓰지 않도록 멈춥니다. 새로 만들려면 파일 이름을 바꿔 두세요.")
    INTERIM.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SHEET_COLS)
        w.writeheader()
        w.writerows(rows)

    n_carried = sum(1 for r in rows if r["label"] and not r["suggested_by"])
    n_sug = sum(1 for r in rows if r["suggested_by"])
    if carried or suggestions:
        print(f"사람이 단 라벨 {n_carried}줄을 옮겼고, 제안 라벨 {n_sug}줄을 채웠습니다(확인 전).")
    boards = defaultdict(int)
    for sid in chosen_ids:
        boards[sent_by_id[sid]["subreddit"]] += 1
    log_counts(run_id=f"labels-{args.split}", stage=f"3b_label_sheet_{args.split}_{args.annotator}",
               script="03b_make_label_sheet.py", input_rows=len(chosen_ids), output_rows=len(rows),
               expands=True, params=f"seed={SEED}; n={SIZES[args.split]}")
    print(f"{args.split}: 문장 {len(chosen_ids)}개 → 절 {len(rows)}개")
    print("게시판별 문장:", ", ".join(f"{k} {v}" for k, v in sorted(boards.items())))
    print(f"저장: {out.relative_to(ROOT)} (로컬 전용), annotations/splits.csv")


if __name__ == "__main__":
    main()
