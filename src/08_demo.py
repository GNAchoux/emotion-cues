"""발표 9·10번 장 시연용: 지어낸 문장을 실제 분류기(04·05)로 돌려 절마다 결과를 저장한다(D-152).

test·dev 데이터와 무관하다(정답 파일·원문을 읽지 않는다). 분류기 코드는 고치지 않고 불러다 쓴다.
05_classify.py와 같은 순서로 판단한다: 단서 추출(04) → decide_label(05) → 규칙 I(동사 없는 조각은 앞 절을 따름).

출력: outputs/demo/demo_output.txt (같은 이름으로 덮어씀)
실행: python src/08_demo.py
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.pipeline_log import log_counts
from lib.segment import split_clauses, split_sentences
from lib.text_preview import normalize_apostrophes

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
OUT = ROOT / "outputs" / "demo" / "demo_output.txt"

# 모두 지어낸 문장(presentation_plan.md 9·10번 장)
EXAMPLES = [
    ("슬라이드 9 시연 입력",
     "I texted her twice and she didn't answer. She must hate me now. I feel so stupid."),
    ("슬라이드 10 ① 잡은 예", "She never texts back first."),
    ("슬라이드 10 ① 놓친 예(처음엔)", "My roommate never texts back first."),
    ("슬라이드 10 ② 잡은 예", "That's such a red flag."),
    ("슬라이드 10 ② 놓친 예", "She's acting shady about it."),
    ("슬라이드 10 ③ 긴 문장", "I called him twice, which he probably ignored on purpose because he's still mad."),
]


def _load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, SRC / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


extract_mod = _load_module("extract_mod", "04_extract.py")
classify_mod = _load_module("classify_mod", "05_classify.py")


def classify_text(text):
    """글 하나 → 절마다 (문장 번호, 절 번호, 절, label, target, rule_id, pattern_ids, baseline)."""
    sentences, _, _ = split_sentences(text)
    rows = []
    for s_idx, sent in enumerate(sentences):
        prev = None
        for c_idx, clause in enumerate(split_clauses(sent)):
            cues = extract_mod.extract_cues(clause)
            label, target, rule = classify_mod.decide_label({cat for _, cat, _ in cues})
            # 규칙 I: 05_classify.classify_all()과 같은 조건
            if (rule == "RULE_DEFAULT_FACT" and c_idx > 0 and prev is not None
                    and not classify_mod.FINITE_VERB.search(normalize_apostrophes(clause))):
                label, target, rule = prev[0], prev[1], "RULE_I_INHERIT_PREV"
            pids = [f"{pid}({cat}: '{hit}')" for pid, cat, hit in cues]
            rows.append((s_idx, c_idx, clause, label, target, rule, pids, classify_mod.baseline_predict(clause)))
            prev = (label, target)
    return rows


def main():
    lines = ["# 시연 출력 — 지어낸 문장으로 분류기(04_extract + 05_classify) 실행 결과",
             "# 칼럼: [문장.절] 레이블 / target / 판단 규칙 / 걸린 pattern_id / 기준선 레이블", ""]
    n_clauses = 0
    for title, text in EXAMPLES:
        lines.append(f"== {title}")
        lines.append(f"입력: {text}")
        for s_idx, c_idx, clause, label, target, rule, pids, base in classify_text(text):
            n_clauses += 1
            lines.append(f"  [{s_idx}.{c_idx}] \"{clause}\"")
            lines.append(f"        레이블={label}  target={target or '-'}  규칙={rule}  기준선={base}")
            lines.append(f"        패턴={', '.join(pids) if pids else '(없음)'}")
        lines.append("")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"저장: {OUT.relative_to(ROOT)}")
    log_counts(run_id="n/a", stage="8_demo_examples", script="08_demo.py",
               input_rows=len(EXAMPLES), output_rows=n_clauses, expands=True)


if __name__ == "__main__":
    main()
