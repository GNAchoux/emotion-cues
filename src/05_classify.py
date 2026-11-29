"""5단계: 04_extract.py가 찾은 단서를 보고 절마다 label(FACT/SPECULATION/FEELING/OTHER)과,
SPECULATION이면 target을 정한다. 판단 순서는 `docs/labeling_guide.md` §3 그대로다:
  1) OTHER(질문·요청·독자에게 말 걸기) → 2) SPECULATION → 3) FEELING → 4) FACT(기본값)
단, "?"로 끝나도 SPECULATION 단서가 있으면 숨은 수사 의문문으로 보고 2)로 넘어간다(§3 단서).

입력: data/processed/clauses.csv, data/processed/cues.csv
출력: data/processed/predictions.csv(⛔ 원문 포함, 로컬 전용)
      clause_id, label, target, rule_id, baseline_label

--eval-dev: annotations/gold_dev_A.csv와 비교해 지표를 계산한다(dev 반복 평가, 절대 규칙 — test는 06에서 1회만).
  출력: outputs/logs/dev_metrics.csv(이어서 기록, 반복마다 한 줄), outputs/figures/dev_confusion_{iter}.png

기준선(`docs/eval_plan.md` §3): text_preview.HEDGE가 걸리면 SPECULATION, 안 걸리면 FACT로만 찍는 더미 분류기.
target 우선순위(여러 단서가 같이 걸리면): MIND > PAST > FUTURE > CAUSE > SELF > LABEL > GENERAL > IF.
  SELF를 LABEL·GENERAL보다 먼저 보는 이유는 가이드 규칙 E'·G(자기 행동·상태에 대한 평가는 LABEL이 아니라 SELF)다.

실행 예:
    python src/05_classify.py
    python src/05_classify.py --eval-dev
"""
import argparse
import csv
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from lib.metrics import accuracy, confusion_matrix, plot_confusion, precision_recall_f1
from lib.pipeline_log import log_counts
from lib.text_preview import HEDGE, normalize_apostrophes

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
ANNOTATIONS = ROOT / "annotations"
OUTPUTS = ROOT / "outputs"

LABELS = ["FACT", "SPECULATION", "FEELING", "OTHER"]
TARGETS = ["MIND", "PAST", "FUTURE", "CAUSE", "SELF", "LABEL", "GENERAL", "IF"]
TARGET_PRIORITY = {t: i for i, t in enumerate(TARGETS)}


FINITE_VERB = re.compile(
    r"\b(?:is|are|was|were|am|be|been|do|does|did|have|has|had|will|would|can|could|should|"
    r"must|shall|may|might|go|went|gone|get|gets|got|say|said|tell|told|ask|asked|think|thought|"
    r"feel|felt|know|knew|want|wanted|need|needed|like|liked|love|loved|hate|hated|make|made|"
    r"take|took|give|gave|come|came|see|saw|look|looked|seem|seemed|try|tried|start|started|"
    r"stop|stopped|leave|left|stay|stayed|call|called|text|texted|cry|cried|work|worked|"
    r"live|lived|move|moved|talk|talked|show|showed|keep|kept)\b|\w+(?:'m|'re|'s|'ve|'d|'ll)\b|"
    r"\w{3,}(?:ed|ing)\b", re.I)


def decide_label(categories):
    """절 하나에 걸린 단서 category 집합(set)을 보고 (label, target, rule_id)를 정한다."""
    if categories & {"OTHER_META", "OTHER_ADDRESS", "OTHER_PLAN", "OTHER_HELPLESS"}:
        return "OTHER", "", "RULE_OTHER_MARKER"

    spec_cats = {c for c in categories if c.startswith("SPEC_")}
    if "QUESTION" in categories and not spec_cats:
        return "OTHER", "", "RULE_BARE_QUESTION"

    if spec_cats:
        target = min((c.removeprefix("SPEC_") for c in spec_cats), key=lambda t: TARGET_PRIORITY[t])
        rule = "RULE_HIDDEN_QUESTION" if "QUESTION" in categories else "RULE_SPECULATION_CUE"
        return "SPECULATION", target, rule

    if categories & {"FEELING_IDIOM", "FEELING_WORD", "FEELING_BODY"}:
        return "FEELING", "", "RULE_FEELING_CUE"

    return "FACT", "", "RULE_DEFAULT_FACT"


def baseline_predict(text):
    """기준선(단서 단어 세기, `docs/eval_plan.md` §3): FACT/SPECULATION만 찍는다."""
    return "SPECULATION" if HEDGE.search(normalize_apostrophes(text)) else "FACT"


def classify_all():
    with open(PROCESSED / "clauses.csv", encoding="utf-8") as f:
        clauses = list(csv.DictReader(f))
    cues_by_clause = defaultdict(set)
    with open(PROCESSED / "cues.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cues_by_clause[row["clause_id"]].add(row["category"])

    rows, prev = [], {}
    for c in clauses:
        label, target, rule = decide_label(cues_by_clause.get(c["clause_id"], set()))
        # 규칙 I(가이드 §4): 동사 없는 조각은 앞 절과 같은 레이블(같은 문장 안에서만).
        if (rule == "RULE_DEFAULT_FACT" and int(c["clause_idx"]) > 0
                and prev.get("sentence_id") == c["sentence_id"]
                and not FINITE_VERB.search(normalize_apostrophes(c["text"]))):
            label, target, rule = prev["label"], prev["target"], "RULE_I_INHERIT_PREV"
        row = {
            "clause_id": c["clause_id"], "label": label, "target": target, "rule_id": rule,
            "baseline_label": baseline_predict(c["text"]),
        }
        rows.append(row)
        prev = {"sentence_id": c["sentence_id"], "label": label, "target": target}

    out_path = PROCESSED / "predictions.csv"
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["clause_id", "label", "target", "rule_id", "baseline_label"])
        w.writeheader()
        w.writerows(rows)
    log_counts(run_id="n/a", stage="5_classify_clauses", script="05_classify.py",
               input_rows=len(clauses), output_rows=len(rows))
    return len(clauses), out_path


def load_gold_dev():
    """annotations/gold_dev_A.csv를 읽는다. clause_hash가 지금의 clauses.csv와 다르면 건너뛴다(D-142)."""
    hash_now = {}
    with open(PROCESSED / "clauses.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hash_now[row["clause_id"]] = row["clause_hash"]

    gold, n_stale = [], 0
    with open(ANNOTATIONS / "gold_dev_A.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if hash_now.get(row["clause_id"]) != row["clause_hash"]:
                n_stale += 1
                continue
            gold.append(row)
    return gold, n_stale


def eval_dev():
    n_clauses, pred_path = classify_all()
    preds = {}
    with open(pred_path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            preds[row["clause_id"]] = row

    gold, n_stale = load_gold_dev()
    if not gold:
        print("dev 정답이 없거나 전부 지문이 달라졌습니다(clauses.csv를 다시 만들었나요?). 평가를 건너뜁니다.")
        return

    y_true = [g["label"] for g in gold]
    y_pred = [preds[g["clause_id"]]["label"] for g in gold]
    y_base = [preds[g["clause_id"]]["baseline_label"] for g in gold]

    acc = accuracy(y_true, y_pred)
    per_label, macro_f1 = precision_recall_f1(y_true, y_pred, LABELS)
    cm = confusion_matrix(y_true, y_pred, LABELS)

    # 기준선: SPECULATION/FACT만 찍으므로 FEELING·OTHER 정답은 전부 틀린 것으로 센다(eval_plan.md §3).
    base_acc = accuracy(y_true, y_base)
    base_per_label, base_spec_f1 = precision_recall_f1(y_true, y_base, LABELS)

    # MIND 재현율: 정답이 SPECULATION(MIND)인 절 중 분류기가 MIND로 맞힌 비율.
    mind_true = [g["target"] for g in gold if g["label"] == "SPECULATION"]
    mind_pred = [preds[g["clause_id"]]["target"] for g in gold if g["label"] == "SPECULATION"]
    if mind_true:
        target_pl, _ = precision_recall_f1(mind_true, mind_pred, sorted(set(mind_true) | set(mind_pred)))
        mind_recall = target_pl.get("MIND", {}).get("recall", 0.0)
    else:
        mind_recall = float("nan")

    iteration = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = OUTPUTS / "logs" / "dev_metrics.csv"
    is_new = not log_path.exists()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["iteration", "n_eval", "n_stale_skipped", "model",
                                           "accuracy", "macro_f1", "speculation_f1", "mind_recall"])
        if is_new:
            w.writeheader()
        w.writerow({"iteration": iteration, "n_eval": len(gold), "n_stale_skipped": n_stale, "model": "classifier",
                    "accuracy": round(acc, 4), "macro_f1": round(macro_f1, 4),
                    "speculation_f1": round(per_label["SPECULATION"]["f1"], 4), "mind_recall": round(mind_recall, 4)})
        w.writerow({"iteration": iteration, "n_eval": len(gold), "n_stale_skipped": n_stale, "model": "baseline",
                    "accuracy": round(base_acc, 4), "macro_f1": round(base_spec_f1, 4),
                    "speculation_f1": round(base_per_label["SPECULATION"]["f1"], 4), "mind_recall": ""})

    fig_path = OUTPUTS / "figures" / f"dev_confusion_{iteration}.png"
    try:
        plot_confusion(cm, LABELS, fig_path, f"dev 혼동 행렬 (n={len(gold)})")
        fig_msg = str(fig_path)
    except ImportError:
        fig_msg = "(matplotlib 미설치. `pip install matplotlib` 뒤에 다시 실행하면 그림이 생긴다)"

    print(f"dev 평가: {len(gold)}절 (지문이 바뀌어 건너뛴 절 {n_stale}개)")
    print(f"  분류기  accuracy={acc:.3f} macro_f1={macro_f1:.3f} SPECULATION_f1={per_label['SPECULATION']['f1']:.3f} "
          f"MIND_recall={mind_recall:.3f}")
    print(f"  기준선  accuracy={base_acc:.3f} SPECULATION_f1={base_per_label['SPECULATION']['f1']:.3f}")
    print(f"저장: {log_path}, {fig_msg}")


def main():
    ap = argparse.ArgumentParser(description="절 분류(규칙 기반) + 기준선 + dev 평가")
    ap.add_argument("--eval-dev", action="store_true", help="annotations/gold_dev_A.csv로 dev 지표 계산")
    args = ap.parse_args()

    if args.eval_dev:
        eval_dev()
    else:
        n_clauses, out_path = classify_all()
        print(f"절 {n_clauses}개 분류 완료 → {out_path}")


if __name__ == "__main__":
    main()
