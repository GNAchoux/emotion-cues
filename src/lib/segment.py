"""본문을 문장으로, 문장을 절(clause)로 나눈다. 라벨링 단위(D-138)이자 03_clean 단계에서 쓰는 모듈.

문장 나누기(split_sentences)
- 줄바꿈은 항상 문장 경계로 본다(마침표 없이 줄을 바꿔 쓰는 글이 많음, 파일럿 메모 §5).
- ! ? 뒤, 그리고 . 뒤에서 나눈다. 단 Mr. / Dr. / e.g. / etc. 같은 약어와, 소문자가 이어지는 말줄임표는 나누지 않는다.
- 이음말(because, and, the …)이나 쉼표로 끝난 줄은 다음 줄과 잇는다.
- 단어 3개 미만인 조각은 버린다(D-140). [NON_EN]이 영어 단어보다 많은 문장도 버린다.

절 나누기(split_clauses)는 아래 설명을 본다.

두 라벨러가 같은 경계로 라벨을 달아야 일치도를 잴 수 있으므로, 절은 사람이 나누지 않고 이 정규식으로 나눈다.
단어 3개 미만인 절("and", "since then")은 앞 절에 붙인다. 잘못 나뉜 절은 라벨링할 때 bad_split=1로 표시하고, 그 사례로 이 정규식을 고친다(dev 세트만).

나누는 곳(접속사·구두점 앞에서 자르고, 접속사는 뒤 절에 붙인다)
- 세미콜론, 양옆에 공백이 있는 대시
- because / but / since / although / though / cause / cuz / which means / that's why 앞
- so: 앞에 쉼표가 있거나 뒤에 주어가 올 때만(강조하는 so는 자르지 않음: "I was so angry")
- and: 뒤에 주어가 올 때만("pizza and pasta"는 자르지 않음)
- when / after / before / while / until: 뒤에 주어가 올 때만

나누지 않는 곳
- 생각을 감싸는 말과 그 내용: "I think he hates me", "I feel like she's lying", "I know he cares"
- 조건문 전체: "If I bring it up, she'll leave" (조건과 결과가 한 덩어리의 예측)
- 관계절: "the guy who texted me"
"""
import re

# ── 문장 나누기 ──
ABBREV = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|St|Jr|Sr|vs|etc|approx|e\.g|i\.e|a\.m|p\.m|U\.S)\.", re.I)
ELLIPSIS_LOWER = re.compile(r"(\.{3,}|…)(?=\s+[a-z])")
SENT_BOUNDARY = re.compile(r"\n+|(?<=[.!?…])\s+|(?<=[.!?…][\"'”’)\]])\s+")
WORD = re.compile(r"[A-Za-z']+")
NON_EN_TOKEN = "[NON_EN]"


# 이음말·쉼표로 끝난 줄은 문장이 끝나지 않은 것으로 보고 다음 줄과 잇는다(줄바꿈에 문장이 잘린 경우).
UNFINISHED_LINE = re.compile(
    r"(?i)(?:,|\b(?:because|and|but|so|or|to|the|a|an|of|with|that|for|when|if|like))[ \t]*\n+[ \t]*(?=\S)")


def split_sentences(text, min_words=3):
    """본문을 문장 목록으로 나눈다. 반환: (문장 목록, 버린 조각 수(짧음), 버린 문장 수(비영어))"""
    text = UNFINISHED_LINE.sub(lambda m: m.group(0).split("\n")[0].rstrip() + " ", text)
    protected = ABBREV.sub(lambda m: m.group(0).replace(".", "\x00"), text)
    protected = ELLIPSIS_LOWER.sub(lambda m: m.group(0).replace(".", "\x01").replace("…", "\x02"), protected)
    kept, n_short, n_non_en = [], 0, 0
    for piece in SENT_BOUNDARY.split(protected):
        s = piece.replace("\x00", ".").replace("\x01", ".").replace("\x02", "…").strip()
        if not s:
            continue
        n_words = len(WORD.findall(s.replace(NON_EN_TOKEN, "")))
        if n_words < min_words:
            n_short += 1
            continue
        if s.count(NON_EN_TOKEN) > n_words:
            n_non_en += 1
            continue
        kept.append(s)
    return kept, n_short, n_non_en


# ── 절 나누기 ──
SUBJ = (r"(?:I|I'm|I've|I'd|he|she|they|we|you|it|this|that|there|"
        r"my|his|her|their|our|nobody|everyone|someone)")

CLAUSE_SPLIT = re.compile(
    rf"\s*;\s*|\s+[-–—]\s+"
    rf"|,?\s+(?=(?:because|but|since|although|though|cause|cuz|which\s+means|that's\s+why)\s)"
    rf"|,\s*(?=so\s)|\s+(?=so\s+{SUBJ}\b)"
    rf"|,\s*(?=and\s+{SUBJ}\b)|\s+(?=and\s+{SUBJ}\s)"
    rf"|,?\s+(?=(?:when|after|before|while|until)\s+{SUBJ}\b)",
    re.I,
)


MIN_CLAUSE_WORDS = 3  # 이보다 짧은 절("and", "since then")은 앞 절에 붙인다(첫 절이면 다음 절에)


def split_clauses(sentence):
    """문장 하나를 절 목록으로 나눈다. 앞뒤 공백과 쉼표는 지운다."""
    parts = [c.strip(" ,") for c in CLAUSE_SPLIT.split(sentence)]
    parts = [c for c in parts if c]
    merged = []
    for part in parts:
        if merged and len(WORD.findall(part)) < MIN_CLAUSE_WORDS:
            merged[-1] = f"{merged[-1]} {part}"
        else:
            merged.append(part)
    if len(merged) > 1 and len(WORD.findall(merged[0])) < MIN_CLAUSE_WORDS:
        merged[1] = f"{merged[0]} {merged[1]}"
        merged.pop(0)
    return merged


if __name__ == "__main__":
    # 지어낸 예시로 동작 확인: python src/lib/segment.py
    cases = {
        "He left without a word, so he must be furious.": 2,
        "I was so angry when he left.": 2,
        "I think he hates me because he never texts back.": 2,
        "If I bring it up, she'll leave.": 1,
        "We met for coffee and I told her everything.": 2,
        "I like pizza and pasta.": 1,
        "It was so bad so I left.": 2,
        "I stayed home since then.": 1,          # 2단어 절 "since then."은 앞 절에 붙임
        "I am so so tired.": 1,
    }
    bad = 0
    for text, want in cases.items():
        got = split_clauses(text)
        ok = len(got) == want
        bad += not ok
        print("OK " if ok else "X  ", " | ".join(got))

    sent_cases = {
        "I met Dr. Kim at 3 p.m. yesterday. It went fine.": 2,
        "We argued... and then he left. I cried so hard!": 2,
        "Lol.\nI went home and slept\nthen I woke up at noon": 2,   # "Lol."은 3단어 미만이라 버림
        'He said "no." Then he walked away.': 2,
        "i went home. i cried a lot.": 2,
        "Things like e.g. pizza are fine. Really fine stuff.": 2,
        "I talked to him because\nhe seemed really upset today.": 1,   # 이음말로 끝난 줄은 이어 붙임
    }
    for text, want in sent_cases.items():
        got, _, _ = split_sentences(text)
        ok = len(got) == want
        bad += not ok
        print("OK " if ok else "X  ", " || ".join(got))
    print("모두 통과" if bad == 0 else f"{bad}건 불일치")
