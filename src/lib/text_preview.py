"""게시판 점검(01)과 수집(02)이 같이 쓰는 미리보기용 정규식과 판정 함수.

여기 정규식은 "게시판 상태를 대략 보는 용도"다. 5단계의 본 추출기와는 별개이며,
여기서 센 숫자를 정확도로 해석하지 않는다(D-120, D-123).
"""
import re

# ── 패턴 매칭용 아포스트로피 정규화(저장된 text는 바꾸지 않음, 04·05가 매칭 직전에만 씀) ──
CURLY_APOSTROPHE = re.compile(r"[‘’ʼʻ]")


def normalize_apostrophes(text):
    """둥근 아포스트로피(’)를 '로 바꾼다. I’m/don’t 같은 축약형이 패턴에 안 걸리는 문제(2026-11-30) 대응."""
    return CURLY_APOSTROPHE.sub("'", text)


# ── 글 상태 판정 ──
REMOVED_TEXT = re.compile(r"^\s*\[(?:deleted|removed)\]\s*$", re.I)
IMAGE_URL = re.compile(r"(?:i\.redd\.it|i\.imgur\.com|\.(?:png|jpe?g|gif|webp)(?:\?|$))", re.I)

# ── 문장 분리(미리보기용): 문장부호 뒤 공백, 또는 줄바꿈 ──
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
WORD = re.compile(r"[A-Za-z']+")

# ── 1인칭 ──
FIRST_PERSON = re.compile(r"\b(?:I(?:'m|'ve|'d|'ll)?|me|my|myself)\b")

# ── 추측 단서 미리보기(D-111 범주를 단순하게 옮김) ──
# 1) 인식동사  2) 인식부사  3) 인식형용사  4) 추측의 뜻이 분명한 조동사 결합  5) 1인칭 완화표현
# may는 날짜(May 3)와 섞이지 않게 소문자만, could·must는 추측 용법(be/have 등)만 잡는다.
HEDGE = re.compile(
    r"\b(?:seem(?:s|ed)?|appear(?:s|ed)?|suppos(?:e|ed)|assum(?:e|ed)|suspect(?:s|ed)?)\b"
    r"|\b(?:maybe|probably|perhaps|possibly|presumably|apparently)\b"
    r"|\b(?:likely|unlikely|possible|probable)\b"
    r"|\bmight\b|(?-i:\bmay\b)(?!\s+\d)"
    r"|\b(?:could|must|would)\s+(?:be|have|feel|think|hate|want|mean)\b"
    r"|\bI\s+(?:think|guess|feel\s+like|wonder|bet|doubt|believe)\b"
    r"|\b(?:idk|i\s+don'?t\s+know\s+(?:if|whether|why|what|how))\b",
    re.I,
)

# ── 다른 사람 언급(미리보기): 3인칭 주격 대명사, 또는 "my/her/his/our + 관계 명사" ──
RELATION = (r"(?:mom|mother|dad|father|parents?|sister|brother|sibling|family|friends?|"
            r"bf|gf|boyfriend|girlfriend|partner|husband|wife|ex|fianc[eé]e?|"
            r"boss|manager|coworkers?|colleagues?|roommates?|classmates?|teacher|"
            r"son|daughter|kids?|cousin|aunt|uncle|grandma|grandpa|in-laws?|crush|date)")
OTHER_PERSON = re.compile(rf"\b(?:he|she|they|(?:my|her|his|our|their)\s+{RELATION})\b", re.I)

# ── 자해·자살 언급(표시용). 내용은 출력하지 않는다 ──
SELFHARM = re.compile(
    r"\b(?:suicid\w*|kill(?:ing)?\s+myself|end(?:ing)?\s+my\s+life|self[-\s]?harm\w*"
    r"|cut(?:ting)?\s+myself|want(?:ed)?\s+to\s+die)\b",
    re.I,
)


def post_kind(p):
    """게시글을 'removed' / 'image' / 'link' / 'text' / 'empty' 중 하나로 분류한다."""
    body = (p.get("selftext") or "").strip()
    if REMOVED_TEXT.match(body) or p.get("removed_by_category"):
        return "removed"
    if p.get("is_gallery") or p.get("post_hint") == "image" or IMAGE_URL.search(p.get("url") or ""):
        if not body:
            return "image"
    if p.get("is_self") is False and not body:
        return "link"
    return "text" if body else "empty"


def split_sentences(text, min_words=3):
    """본문을 문장으로 나눈다(미리보기용). 단어가 min_words개 미만인 조각은 버린다."""
    return [s.strip() for s in SENT_SPLIT.split(text) if len(WORD.findall(s)) >= min_words]
