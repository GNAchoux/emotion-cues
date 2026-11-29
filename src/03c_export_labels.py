"""3단계 라벨 내보내기: 다 채운 라벨링 시트에서 원문을 빼고 ID와 라벨만 annotations/로 옮긴다.

- 입력: data/interim/label_sheet_{split}_{annotator}.csv (⛔ 로컬 전용)
- 출력: annotations/gold_{split}_{annotator}.csv (✅ 원문 없음, 커밋 가능)
  clause_hash를 함께 남겨, 나중에 절 분리 규칙이 바뀌면 내용이 달라진 라벨을 찾아낼 수 있게 한다.

값을 검사해서, 잘못 적힌 칸이 있으면 몇 번째 줄인지 알려 주고 멈춘다.

제안 라벨(D-144): suggested_by가 있는 줄은 사람이 확인해 checked=1을 적은 경우에만 내보낸다.
source 칸에 라벨의 출처를 남긴다: A(직접 단 라벨) / A_accepted(제안을 그대로 받음) / A_edited(제안을 고침).
보고서에서 제안을 받아들인 비율을 밝히기 위함이다.
label은 전체 이름이나 한 글자 약어로 적어도 된다: F=FACT, S=SPECULATION, E=FEELING(Emotion), O=OTHER(숫자 0도 OTHER로 받음).

실행 예:
    python src/03c_export_labels.py --split dev --annotator A
"""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"FACT": "FACT", "F": "FACT", "SPECULATION": "SPECULATION", "S": "SPECULATION",
          "FEELING": "FEELING", "E": "FEELING", "OTHER": "OTHER", "O": "OTHER",
          "0": "OTHER"}  # 알파벳 O 대신 숫자 0을 적는 실수가 잦아 함께 받는다(2026-11-29)
TARGETS = {"MIND", "FUTURE", "CAUSE", "LABEL", "GENERAL", "IF", "SELF", "PAST"}  # PAST: D-148


def main():
    ap = argparse.ArgumentParser(description="라벨링 시트 → 원문 없는 정답 파일")
    ap.add_argument("--split", choices=["dev", "test"], required=True)
    ap.add_argument("--annotator", default="A")
    ap.add_argument("--allow-blank", action="store_true", help="라벨을 다 못 채웠어도 채운 줄만 내보낸다")
    args = ap.parse_args()

    src = ROOT / "data" / "interim" / f"label_sheet_{args.split}_{args.annotator}.csv"
    with open(src, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    out_rows, errors, blank, unchecked = [], [], 0, 0
    for i, r in enumerate(rows, start=2):  # 1번 줄은 머리글
        raw_label = (r.get("label") or "").strip().upper()
        suggested = (r.get("suggested_by") or "").strip()
        if suggested and (r.get("checked") or "").strip() != "1":
            unchecked += 1
            continue
        if not raw_label:
            blank += 1
            continue
        label = LABELS.get(raw_label)
        target = (r.get("target") or "").strip().upper()
        bad_split = (r.get("bad_split") or "").strip() or "0"
        if label is None:
            errors.append(f"{i}번 줄: label '{r['label']}'은 쓸 수 없습니다")
            continue
        if label == "SPECULATION" and target not in TARGETS:
            errors.append(f"{i}번 줄: SPECULATION에는 target이 필요합니다({', '.join(sorted(TARGETS))})")
        if label != "SPECULATION" and target:
            errors.append(f"{i}번 줄: target은 SPECULATION일 때만 적습니다")
        if bad_split not in {"0", "1"}:
            errors.append(f"{i}번 줄: bad_split은 0 또는 1입니다")
        if not suggested:
            source = args.annotator
        else:
            same = (label == LABELS.get((r.get("suggested_label") or "").strip().upper())
                    and target == (r.get("suggested_target") or "").strip().upper())
            source = f"{args.annotator}_accepted" if same else f"{args.annotator}_edited"
        out_rows.append({"clause_id": r["clause_id"], "clause_hash": r["clause_hash"], "annotator": args.annotator,
                         "source": source, "label": label, "target": target, "bad_split": bad_split,
                         "note": (r.get("note") or "").strip()})

    if errors:
        print("\n".join(errors[:30]))
        raise SystemExit(f"잘못된 칸 {len(errors)}개. 고친 뒤 다시 실행하세요.")
    if (blank or unchecked) and not args.allow_blank:
        raise SystemExit(f"라벨이 빈 줄 {blank}개, 확인(checked=1) 안 한 제안 줄 {unchecked}개가 있습니다. "
                         "다 채우거나 --allow-blank로 채운 줄만 내보내세요.")

    out = ROOT / "annotations" / f"gold_{args.split}_{args.annotator}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["clause_id", "clause_hash", "annotator", "source", "label", "target", "bad_split", "note"])
        w.writeheader()
        w.writerows(out_rows)

    counts = {}
    for r in out_rows:
        counts[r["label"]] = counts.get(r["label"], 0) + 1
    print(f"내보낸 절 {len(out_rows)}개(빈 줄 {blank}개, 확인 안 한 제안 {unchecked}개):",
          ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    src_counts = {}
    for r in out_rows:
        src_counts[r["source"]] = src_counts.get(r["source"], 0) + 1
    print("출처:", ", ".join(f"{k} {v}" for k, v in sorted(src_counts.items())))
    print(f"저장: {out.relative_to(ROOT)} (원문 없음, 커밋 가능)")
    print("⚠ note 칸에 원문을 옮겨 적지 않았는지 커밋 전에 확인하세요.")


if __name__ == "__main__":
    main()
