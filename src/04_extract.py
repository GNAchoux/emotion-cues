"""4단계: 절마다 단서를 찾는다(정규식, pattern_id). 레이블은 정하지 않는다 — 05_classify.py가
이 단서를 보고 라벨링 가이드 §3 판단 순서대로 label·target을 정한다.

패턴은 `docs/labeling_guide.md` §2(레이블 정의)·§4(애매한 경우 규칙)를 그대로 정규식으로 옮긴 v1이다.
dev로만 고치고(절대 규칙), 놓친/잘못 잡은 사례는 `docs/notes/iteration_log.md`에 pattern_id로 기록한다.

입력: data/processed/clauses.csv
출력: data/processed/cues.csv (⛔ 원문 포함, 로컬 전용) — clause_id, pattern_id, category, cue_text
      절 하나에 단서가 여러 개 걸리면 여러 줄로 나온다. 하나도 안 걸리면 cues.csv에 행이 없다(FACT 기본값, 05가 처리).

실행 예:
    python src/04_extract.py
"""
import csv
import re
from pathlib import Path

from lib.pipeline_log import log_counts
from lib.text_preview import normalize_apostrophes

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

# 대명사 외에, 관계 명사(내 친구, 그의 엄마 등)로 타인을 가리키는 경우도 포함한다.
OTHER_3P = (r"(?:he|she|they|him|her|them|people|everyone|others|"
            r"(?:my|his|her|their|our)\s+(?:mom|dad|mother|father|sister|brother|(?:best\s+)?friend|"
            r"boyfriend|girlfriend|wife|husband|ex|boss|coworker|roommate|kids?|parents?|bf|gf))")

# (pattern_id, category, 정규식) — category는 05_classify.py가 우선순위대로 보는 이름이다.
PATTERNS = [
    # ── OTHER: 질문·요청·독자에게 말 걸기·글에 대한 말(가이드 §2 OTHER, §3-1) ──
    ("OTH_META_01", "OTHER_META", r"\b(?:sorry\s+for\s+the|sorry\s+(?:this|if)|throwaway(?:\s+account)?|tl\s*;?\s*dr)\b"),
    ("OTH_ADDR_01", "OTHER_ADDRESS", r"\b(?:imagine|picture)\s+(?:you|being|if\s+you)\b"),
    ("OTH_PLAN_01", "OTHER_PLAN", r"\bI(?:'m|\s+am)\s+(?:going\s+to|gonna|planning\s+to)\s+\w"),
    ("OTH_HELP_01", "OTHER_HELPLESS", r"\bI\s+don'?t\s+know\s+what\s+to\s+do\b|\bidk\s+what\s+to\s+do\b"),

    # ── SPECULATION: target=MIND(타인의 생각·감정·의도, D-136) ──
    ("SPEC_MIND_01", "SPEC_MIND", rf"\b{OTHER_3P}\b[^.?!]{{0,40}}\b(?:obviously|clearly|definitely|probably|totally)\b"
                                   rf"[^.?!]{{0,20}}\b(?:hates?|loves?|cares?|wants?|thinks?|knows?|feels?|means?)\b"),
    ("SPEC_MIND_02", "SPEC_MIND", rf"\bI\s+(?:know|think|feel\s+like|bet|guess|suspect)\b[^.?!]{{0,15}}\b{OTHER_3P}\b"),
    ("SPEC_MIND_03", "SPEC_MIND", rf"\b{OTHER_3P}\s+(?:\w+\s+){{0,2}}(?:hates?|hated|loves?|loved|cares?|cared|"
                                   r"wants?|wanted|means?|meant|knows?|knew|thinks?|thought|feels?|felt|realiz(?:es?|ed)|"
                                   r"doesn'?t\s+care|is\s+(?:sick|done|over)\s+(?:with|of))\b"),
    ("SPEC_MIND_04", "SPEC_MIND", rf"\bI\s+don'?t\s+think\b[^.?!]{{0,20}}\b{OTHER_3P}\b"),
    ("SPEC_MIND_05", "SPEC_MIND", r"\bnot\s+even\b[^.?!]{0,30}\b(?:loves?|cares?)\s+me\b"),
    ("SPEC_MIND_06", "SPEC_MIND", r"\bfrowned\s+upon\b|\bperceiv(?:es?|ing)\b"),
    # 가이드 §4 규칙 A("다른 사람의 감정을 단정" → SPECULATION(MIND), 예시: *She was furious.*)를 그대로 구현.
    ("SPEC_MIND_07", "SPEC_MIND", rf"\b{OTHER_3P}\s+(?:was|were|is|are)\s+(?:furious|happy|sad|upset|angry|mad|"
                                   rf"relieved|annoyed|thrilled|devastated|heartbroken|jealous|proud|disappointed)\b"),

    # ── SPECULATION: target=PAST(보지 못한 과거 행동 의심, D-148) ──
    ("SPEC_PAST_01", "SPEC_PAST", rf"\bhas\s+{OTHER_3P}\s+(?:ever\s+)?done\s+this\b.*\bbefore\b|"
                                   rf"\bhas\s+{OTHER_3P}\s+done\s+this\s+before\b"),
    ("SPEC_PAST_02", "SPEC_PAST", r"\bthis\s+(?:isn'?t|wasn'?t)\s+the\s+first\s+time\b"),
    ("SPEC_PAST_03", "SPEC_PAST", rf"\bI\s+bet\s+{OTHER_3P}\b[^.?!]{{0,15}}\b(?:done|has|have)\b[^.?!]{{0,15}}\bbefore\b"),

    # ── SPECULATION: target=FUTURE(앞일 예측) ──
    ("SPEC_FUTURE_01", "SPEC_FUTURE", r"\b(?:will|'ll|gonna|going\s+to)\b[^.?!]{0,20}"
                                       r"\b(?:leave|hate|dump|break\s+up|regret|end|ruin|forget|never\s+change)\b"),
    ("SPEC_FUTURE_02", "SPEC_FUTURE", r"\bwill\s+be\s+(?:extremely\s+|absolutely\s+)?"
                                       r"(?:obvious|awkward|different|weird|over|done|mad|upset)\b"),

    # ── SPECULATION: target=CAUSE(원인·의미 해석) ──
    ("SPEC_CAUSE_01", "SPEC_CAUSE", r"\bthat'?s\s+(?:why|what|the\s+reason)\b(?!\s+I\s+feel)|"
                                     r"\bbecause\s+of\s+(?:that|it|this|them|him|her)\b"),
    ("SPEC_CAUSE_02", "SPEC_CAUSE", r"\bcauses?\s+(?:a\s+lot\s+of\s+)?problems\b"),

    # ── SPECULATION: target=SELF(자기 자신에 대한 해석, D-139) — LABEL·GENERAL보다 먼저 본다 ──
    ("SPEC_SELF_01", "SPEC_SELF", r"\bI(?:'m|\s+am)\s+(?:just\s+)?(?:bad\s+at|the\s+problem|a\s+mess|broken|"
                                   r"too\s+sensitive|too\s+much)\b"),
    ("SPEC_SELF_02", "SPEC_SELF", r"\bI\s+(?:always|constantly)\s+(?:mess\s+up|overthink|ruin|screw\s+up)\b"),
    ("SPEC_SELF_03", "SPEC_SELF", r"\bI\s+think\s+I'?m\s+just\b|\bI\s+guess\s+I'?m\s+just\b"),
    ("SPEC_SELF_04", "SPEC_SELF", r"\beating\s+me\s+alive\b|\blife\s+has\s+fallen\s+apart\b"),
    ("SPEC_SELF_05", "SPEC_SELF", r"\bstruggling\s+(?:with|more)\b|\bweighing\s+on\s+me\b|\bmistrust\b"),
    ("SPEC_SELF_06", "SPEC_SELF", r"\bI\s+don'?t\s+want\s+to\s+think\s+about\b"),
    ("SPEC_SELF_07", "SPEC_SELF", r"\bI\s+feel\s+I(?:'m|\s+am)\s+too\s+\w+"),

    # ── SPECULATION: target=LABEL(평가·꼬리표) ──
    ("SPEC_LABEL_01", "SPEC_LABEL", r"\b(?:rude|selfish|toxic|manipulative|immature|pathetic|ridiculous|"
                                     r"crazy|insane|awful|terrible|horrible|annoying|childish|dramatic|insensitive|"
                                     r"abusive)\b"),
    ("SPEC_LABEL_02", "SPEC_LABEL", r"\btrust\s+issues\b|\bred\s+flag\b|\bbad\s+idea\b|\bdodge(?:d|s)?\s+a\s+bullet\b"),
    ("SPEC_LABEL_03", "SPEC_LABEL", r"\bwhat'?s?\s+(?:is\s+)?wrong\s+with\s+\w+"),

    # ── SPECULATION: target=GENERAL(지나친 일반화) ──
    ("SPEC_GENERAL_01", "SPEC_GENERAL", r"\b(?:nobody|no\s*one|everybody)\s+(?:ever\s+)?\w+s?\b"),
    ("SPEC_GENERAL_02", "SPEC_GENERAL", rf"\b{OTHER_3P}\s+never\b|\balways\s+(?:does|says?|ignores?)\b"),
    ("SPEC_GENERAL_03", "SPEC_GENERAL", r"\bhave\s+no\s*one\b|\bfirm\s+believer\b"),

    # ── SPECULATION: target=IF(반사실·가정·후회) ──
    ("SPEC_IF_01", "SPEC_IF", r"\bshould(?:'ve|\s+have)\b|\bshouldn'?t\s+have\b|\bcould(?:'ve|\s+have)\b|"
                              r"\bwish\s+I\s+(?:had|would)\b|\bif\s+only\b"),

    # ── FEELING: "feel like" + 자기 몸·감정 반응의 관용적 과장(D-148, 규칙 P) — MIND_02보다 먼저 본다 ──
    ("FEEL_IDIOM_01", "FEELING_IDIOM", r"\bI\s+fe(?:el|lt)\s+like\s+I(?:'m|\s+was|\s+am)?\s*"
                                        r"(?:about\s+to\s+cry|going\s+crazy|dying|melting|exploding|losing\s+it)\b"),

    # ── FEELING: 자기 감정 단어 ──
    ("FEEL_WORD_01", "FEELING_WORD", r"\bI(?:'m|'ve\s+(?:just\s+)?felt|\s+am|\s+was|\s+were|\s+felt|\s+feel|"
                                      r"\s+get|\s+got|\s+just)\s*(?:so\s+|really\s+|just\s+|too\s+)*"
                                      r"(?:anxious|angry|sad|embarrassed|overwhelmed|exhausted|nervous|awkward|"
                                      r"ashamed|hurt|happy|relieved|guilty|frustrated|furious|terrified|scared|"
                                      r"lonely|heartbroken|devastated|panicking|panicked|tired|depressed)\b"),
    ("FEEL_WORD_02", "FEELING_WORD", r"\bpiss(?:es|ed)?\s+(?:me\s+)?off\b|\bfreaking\s+out\b|\bfed\s+up\b"),
    ("FEEL_WORD_03", "FEELING_WORD", r"\bfelt\s+pressure\b|\bmy\s+safe\s+space\b|\bfeels?\s+(?:really\s+|so\s+)?(?:good|great)\b"),

    # ── FEELING: 자기 몸의 감각 ──
    ("FEEL_BODY_01", "FEELING_BODY", r"\bmy\s+(?:chest|stomach|heart|hands?)\s+(?:was|were|felt|is|are)?\s*"
                                      r"(?:tight|racing|pounding|shaking|sinking|hurt(?:ing)?)\b"),
    ("FEEL_BODY_02", "FEELING_BODY", r"\bI\s+(?:was|started)\s+(?:shaking|crying|sweating|throwing\s+up|"
                                      r"hyperventilating)\b"),
]
COMPILED = [(pid, cat, re.compile(pat, re.I)) for pid, cat, pat in PATTERNS]
QUESTION = re.compile(r"\?\s*$")


def extract_cues(text):
    """절 텍스트 하나에서 걸리는 단서를 전부 돌려준다: [(pattern_id, category, 걸린 부분)]."""
    text = normalize_apostrophes(text)
    cues = []
    for pid, cat, rx in COMPILED:
        m = rx.search(text)
        if m:
            cues.append((pid, cat, m.group(0)))
    if QUESTION.search(text):
        cues.append(("QUESTION_MARK", "QUESTION", "?"))
    return cues


def main():
    with open(PROCESSED / "clauses.csv", encoding="utf-8") as f:
        clauses = list(csv.DictReader(f))

    rows = []
    n_with_cue = 0
    for c in clauses:
        cues = extract_cues(c["text"])
        if any(cat != "QUESTION" for _, cat, _ in cues):
            n_with_cue += 1
        for pid, cat, cue_text in cues:
            rows.append({"clause_id": c["clause_id"], "pattern_id": pid, "category": cat, "cue_text": cue_text})

    out_path = PROCESSED / "cues.csv"
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["clause_id", "pattern_id", "category", "cue_text"])
        w.writeheader()
        w.writerows(rows)

    log_counts(run_id="n/a", stage="4_extract_cues", script="04_extract.py",
               input_rows=len(clauses), output_rows=len(rows), expands=True,
               drop_reason=f"단서 있는 절 {n_with_cue}/{len(clauses)}(질문 표시 제외)")
    print(f"절 {len(clauses)}개 중 단서 있는 절 {n_with_cue}개, 단서 매칭 {len(rows)}건 → {out_path}")


if __name__ == "__main__":
    main()
