"""6단계: 평가(`docs/eval_plan.md` 절차 5~7).

기본 실행: test 1회 평가(§2 지표 + §3 베이스라인 + §4 목표치 확인, D-010 — 이 스크립트로 한 번만 돌린다).
--ablation: dev에서만 규칙 그룹별 절제 실험(§5, 여러 번 가능).
--thinking-trap: Thinking Trap(Sharma 외 2023, ACL) MIND 재현율 외부 검증(§6, 공개 데이터라 여러 번 가능).

Claude는 annotations/gold_test_A.csv의 개별 행(label·target)을 직접 읽거나 보지 않는다(D-144).
이 스크립트가 계산한 집계 지표만 outputs/에 남기고 화면에 찍는다.

입력: data/processed/clauses.csv, annotations/gold_test_A.csv·gold_dev_A.csv
출력: outputs/logs/test_metrics.csv, outputs/figures/test_confusion_*.png,
      outputs/logs/dev_ablation.csv(--ablation), outputs/logs/thinking_trap_validation.csv(--thinking-trap)

실행 예:
    python src/06_evaluate.py
    python src/06_evaluate.py --ablation
    python src/06_evaluate.py --thinking-trap
"""
import argparse
import csv
import importlib.util
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from lib.metrics import accuracy, confusion_matrix, plot_confusion, precision_recall_f1
from lib.pipeline_log import log_counts
from lib.segment import split_clauses, split_sentences
from lib.text_preview import normalize_apostrophes

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
PROCESSED = ROOT / "data" / "processed"
ANNOTATIONS = ROOT / "annotations"
OUTPUTS = ROOT / "outputs"
EXTERNAL = ROOT / "data" / "external"


def _load_module(name, filename):
    """04_extract.py·05_classify.py처럼 숫자로 시작해 `import`로 못 불러오는 파일을 불러온다."""
    spec = importlib.util.spec_from_file_location(name, SRC / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


extract_mod = _load_module("extract_mod", "04_extract.py")
classify_mod = _load_module("classify_mod", "05_classify.py")
LABELS = classify_mod.LABELS

TARGET_PLAN = {"accuracy_gain_pp": 10, "speculation_f1": 0.55, "mind_recall": 0.50}  # eval_plan.md §4 보수적 안


def load_clauses():
    with open(PROCESSED / "clauses.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_gold(split, annotator="A"):
    """annotations/gold_{split}_{annotator}.csv를 읽는다. clause_hash가 지금의 clauses.csv와 다르면 건너뛴다(D-142)."""
    hash_now = {c["clause_id"]: c["clause_hash"] for c in load_clauses()}
    gold, n_stale = [], 0
    with open(ANNOTATIONS / f"gold_{split}_{annotator}.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if hash_now.get(row["clause_id"]) != row["clause_hash"]:
                n_stale += 1
                continue
            gold.append(row)
    return gold, n_stale


def score(gold, preds):
    """gold(라벨 목록)와 preds({clause_id: {label, target, ...}})로 지표를 계산한다."""
    y_true = [g["label"] for g in gold]
    y_pred = [preds[g["clause_id"]]["label"] for g in gold]
    acc = accuracy(y_true, y_pred)
    per_label, macro_f1 = precision_recall_f1(y_true, y_pred, LABELS)

    mind_true = [g["target"] for g in gold if g["label"] == "SPECULATION"]
    mind_pred = [preds[g["clause_id"]]["target"] for g in gold if g["label"] == "SPECULATION"]
    if mind_true:
        target_pl, _ = precision_recall_f1(mind_true, mind_pred, sorted(set(mind_true) | set(mind_pred)))
        mind_recall = target_pl.get("MIND", {}).get("recall", 0.0)
    else:
        mind_recall = float("nan")

    # target 다중분류 정확도(eval_plan.md §2): label을 틀리면 target도 틀린 것으로 센다.
    spec_gold = [g for g in gold if g["label"] == "SPECULATION"]
    target_hits = sum(preds[g["clause_id"]]["label"] == "SPECULATION"
                       and preds[g["clause_id"]]["target"] == g["target"] for g in spec_gold)
    target_acc = target_hits / len(spec_gold) if spec_gold else float("nan")

    return {"acc": acc, "per_label": per_label, "macro_f1": macro_f1,
            "mind_recall": mind_recall, "target_acc": target_acc}


def eval_test():
    gold, n_stale = load_gold("test")
    if n_stale:
        print(f"경고: test 정답 {n_stale}개의 clause_hash가 지금 clauses.csv와 다릅니다"
              "(절 분리 규칙이 바뀐 뒤 다시 라벨링하지 않았을 수 있습니다).")
        print("eval_plan.md §1·D-142에 따라 평가를 하지 않습니다. 03_clean.py를 다시 돌렸거나 segment.py를 고쳤는지 먼저 확인하세요.")
        return
    if not gold:
        print("test 정답이 없습니다(annotations/gold_test_A.csv 확인).")
        return

    extract_mod.main()
    n_clauses, pred_path = classify_mod.classify_all()
    preds = {}
    with open(pred_path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            preds[row["clause_id"]] = row

    m = score(gold, preds)
    y_true = [g["label"] for g in gold]
    y_base = [preds[g["clause_id"]]["baseline_label"] for g in gold]
    base_acc = accuracy(y_true, y_base)
    base_per_label, _ = precision_recall_f1(y_true, y_base, LABELS)
    cm = confusion_matrix(y_true, [preds[g["clause_id"]]["label"] for g in gold], LABELS)

    gain_pp = (m["acc"] - base_acc) * 100
    meets = {
        "accuracy_gain10": gain_pp >= TARGET_PLAN["accuracy_gain_pp"],
        "speculation_f1_055": m["per_label"]["SPECULATION"]["f1"] >= TARGET_PLAN["speculation_f1"],
        "mind_recall_050": m["mind_recall"] >= TARGET_PLAN["mind_recall"],
    }

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = OUTPUTS / "logs" / "test_metrics.csv"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not log_path.exists()
    with open(log_path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[
            "timestamp", "n_eval", "model", "accuracy", "macro_f1", "speculation_f1",
            "mind_recall", "target_multiclass_acc", "meets_accuracy_gain10",
            "meets_speculation_f1_055", "meets_mind_recall_050"])
        if is_new:
            w.writeheader()
        w.writerow({"timestamp": ts, "n_eval": len(gold), "model": "classifier",
                    "accuracy": round(m["acc"], 4), "macro_f1": round(m["macro_f1"], 4),
                    "speculation_f1": round(m["per_label"]["SPECULATION"]["f1"], 4),
                    "mind_recall": round(m["mind_recall"], 4), "target_multiclass_acc": round(m["target_acc"], 4),
                    "meets_accuracy_gain10": meets["accuracy_gain10"],
                    "meets_speculation_f1_055": meets["speculation_f1_055"],
                    "meets_mind_recall_050": meets["mind_recall_050"]})
        w.writerow({"timestamp": ts, "n_eval": len(gold), "model": "baseline",
                    "accuracy": round(base_acc, 4), "macro_f1": "",
                    "speculation_f1": round(base_per_label["SPECULATION"]["f1"], 4),
                    "mind_recall": "", "target_multiclass_acc": "",
                    "meets_accuracy_gain10": "", "meets_speculation_f1_055": "", "meets_mind_recall_050": ""})

    fig_path = OUTPUTS / "figures" / f"test_confusion_{ts}.png"
    try:
        plot_confusion(cm, LABELS, fig_path, f"test 혼동 행렬 (n={len(gold)})")
        fig_msg = str(fig_path)
    except ImportError:
        fig_msg = "(matplotlib 미설치)"

    print(f"test 평가(1회, n={len(gold)})")
    print(f"  분류기  accuracy={m['acc']:.3f} macro_f1={m['macro_f1']:.3f} "
          f"SPECULATION_f1={m['per_label']['SPECULATION']['f1']:.3f} MIND_recall={m['mind_recall']:.3f} "
          f"target_acc={m['target_acc']:.3f}")
    print(f"  기준선  accuracy={base_acc:.3f} SPECULATION_f1={base_per_label['SPECULATION']['f1']:.3f} "
          f"(분류기 +{gain_pp:.1f}%p)")
    print(f"  목표치(eval_plan.md §4 보수적 안) 달성 여부: {meets}")
    print(f"저장: {log_path}, {fig_msg}")

    log_counts(run_id="n/a", stage="6_evaluate_test", script="06_evaluate.py",
               input_rows=len(gold), output_rows=len(gold))


# ── --ablation: dev에서만, 규칙 그룹별로 단서 category를 빼고 다시 채점(eval_plan.md §5) ──
ABLATION_GROUPS = {
    "OTHER_MARKERS": {"OTHER_META", "OTHER_ADDRESS", "OTHER_PLAN", "OTHER_HELPLESS"},
    "SPEC_MIND": {"SPEC_MIND"},
    "SPEC_PAST": {"SPEC_PAST"},
    "SPEC_FUTURE": {"SPEC_FUTURE"},
    "SPEC_CAUSE": {"SPEC_CAUSE"},
    "SPEC_SELF": {"SPEC_SELF"},
    "SPEC_LABEL": {"SPEC_LABEL"},
    "SPEC_GENERAL": {"SPEC_GENERAL"},
    "SPEC_IF": {"SPEC_IF"},
    "FEELING_IDIOM": {"FEELING_IDIOM"},
    "FEELING_WORD": {"FEELING_WORD"},
    "FEELING_BODY": {"FEELING_BODY"},
}


def classify_with_ablation(clauses, cues_by_clause, exclude_categories=frozenset(), disable_inherit=False):
    preds, prev = {}, {}
    for c in clauses:
        cats = {cat for cat in cues_by_clause.get(c["clause_id"], set()) if cat not in exclude_categories}
        label, target, rule = classify_mod.decide_label(cats)
        if (not disable_inherit and rule == "RULE_DEFAULT_FACT" and int(c["clause_idx"]) > 0
                and prev.get("sentence_id") == c["sentence_id"]
                and not classify_mod.FINITE_VERB.search(normalize_apostrophes(c["text"]))):
            label, target = prev["label"], prev["target"]
        preds[c["clause_id"]] = {"label": label, "target": target}
        prev = {"sentence_id": c["sentence_id"], "label": label, "target": target}
    return preds


def run_ablation():
    extract_mod.main()
    clauses = load_clauses()
    cues_by_clause = defaultdict(set)
    with open(PROCESSED / "cues.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cues_by_clause[row["clause_id"]].add(row["category"])

    gold, n_stale = load_gold("dev")
    if not gold:
        print("dev 정답이 없거나 전부 지문이 바뀌었습니다.")
        return

    def row_for(name, preds):
        m = score(gold, preds)
        return {"group": name, "accuracy": round(m["acc"], 4), "macro_f1": round(m["macro_f1"], 4),
                "speculation_f1": round(m["per_label"]["SPECULATION"]["f1"], 4),
                "mind_recall": round(m["mind_recall"], 4)}

    full = row_for("(전체, 절제 없음)", classify_with_ablation(clauses, cues_by_clause))
    rows = [dict(full, delta_accuracy=0.0, delta_macro_f1=0.0)]
    for name, cats in ABLATION_GROUPS.items():
        r = row_for(name, classify_with_ablation(clauses, cues_by_clause, exclude_categories=cats))
        r["delta_accuracy"] = round(r["accuracy"] - full["accuracy"], 4)
        r["delta_macro_f1"] = round(r["macro_f1"] - full["macro_f1"], 4)
        rows.append(r)
    r = row_for("CLAUSE_INHERIT(규칙 I)", classify_with_ablation(clauses, cues_by_clause, disable_inherit=True))
    r["delta_accuracy"] = round(r["accuracy"] - full["accuracy"], 4)
    r["delta_macro_f1"] = round(r["macro_f1"] - full["macro_f1"], 4)
    rows.append(r)

    out_path = OUTPUTS / "logs" / "dev_ablation.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["group", "accuracy", "macro_f1", "speculation_f1", "mind_recall",
                                           "delta_accuracy", "delta_macro_f1"])
        w.writeheader()
        w.writerows(rows)

    print(f"dev 절제 실험(n={len(gold)}, 지문 불일치로 건너뛴 절 {n_stale}개) → {out_path}")
    for r in rows:
        print(f"  {r['group']:<22} acc={r['accuracy']:.3f}(Δ{r['delta_accuracy']:+.3f}) "
              f"macro_f1={r['macro_f1']:.3f}(Δ{r['delta_macro_f1']:+.3f}) "
              f"SPECULATION_f1={r['speculation_f1']:.3f} MIND_recall={r['mind_recall']:.3f}")


# ── --thinking-trap: 외부 타당도 검증(eval_plan.md §6) ──
# Sharma, Lin, Miner, Atkins & Althoff(2023) ACL, "Cognitive Reframing of Negative Thoughts through
# Human-Language Model Interaction" — https://github.com/behavioral-data/Cognitive-Reframing
# LICENSE.md: CC BY-NC-ND 4.0(비영리·출처 표시, 변형 재배포 금지, D-150). 로컬 검증에만 쓰고 재배포하지 않는다.
THINKING_TRAP_URL = "https://raw.githubusercontent.com/behavioral-data/Cognitive-Reframing/main/data/thinking_traps.jsonl"
THINKING_TRAP_PATH = EXTERNAL / "thinking_traps.jsonl"


def download_thinking_trap():
    if THINKING_TRAP_PATH.exists():
        return
    import requests
    THINKING_TRAP_PATH.parent.mkdir(parents=True, exist_ok=True)
    resp = requests.get(THINKING_TRAP_URL,
                         headers={"User-Agent": "epp-emotion-cues/0.1 (university class project)"}, timeout=30)
    resp.raise_for_status()
    THINKING_TRAP_PATH.write_text(resp.text, encoding="utf-8")


def predict_clause_label(text):
    cues = extract_mod.extract_cues(text)
    categories = {cat for _, cat, _ in cues}
    label, target, _ = classify_mod.decide_label(categories)
    return label, target


def run_thinking_trap():
    download_thinking_trap()

    n_mind, n_hit = 0, 0
    with open(THINKING_TRAP_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if "mind reading" not in row.get("completion", "").strip().lower():
                continue
            n_mind += 1
            prompt = re.sub(r"-+>\s*$", "", row["prompt"]).strip()
            sentences, _, _ = split_sentences(prompt)
            hit = any(predict_clause_label(clause)[:2] == ("SPECULATION", "MIND")
                      for sent in sentences for clause in split_clauses(sent))
            n_hit += hit

    recall = n_hit / n_mind if n_mind else float("nan")
    out_path = OUTPUTS / "logs" / "thinking_trap_validation.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["n_mindreading", "n_detected_as_mind", "mind_recall", "source"])
        w.writeheader()
        w.writerow({"n_mindreading": n_mind, "n_detected_as_mind": n_hit, "mind_recall": round(recall, 4),
                    "source": "Sharma et al. 2023 ACL, Cognitive-Reframing/data/thinking_traps.jsonl"})

    print(f"Thinking Trap 외부 검증: mind reading 문장 {n_mind}개 중 {n_hit}개를 SPECULATION(MIND)으로 잡음 "
          f"(재현율={recall:.3f}) → {out_path}")
    log_counts(run_id="n/a", stage="6_thinking_trap_validation", script="06_evaluate.py",
               input_rows=n_mind, output_rows=n_hit)


def main():
    ap = argparse.ArgumentParser(description="test 1회 평가(기본) + dev 절제 실험 + 외부 데이터 검증(6단계)")
    ap.add_argument("--ablation", action="store_true", help="dev에서 규칙 그룹별 절제 실험(§5, 여러 번 가능)")
    ap.add_argument("--thinking-trap", action="store_true", help="Thinking Trap 외부 타당도 검증(§6, 여러 번 가능)")
    args = ap.parse_args()

    if args.ablation:
        run_ablation()
    elif args.thinking_trap:
        run_thinking_trap()
    else:
        eval_test()


if __name__ == "__main__":
    main()
