"""게시글 본문을 정제한다(03_clean에서 쓰고, 02b 읽기 샘플의 마스킹도 여기 것을 쓴다).

정제 기준은 파일럿 데이터로 정했다(D-140).
- 지우는 것: TL;DR 문단, 첫 문단이 아닌 EDIT/UPDATE 문단, 마크다운 기호, HTML 기호, 이모지, 보이지 않는 문자
- 바꾸는 것: 이메일 [EMAIL], 링크 [URL], u/사용자 [USER], r/게시판 [SUB], 라틴 문자가 아닌 글자 덩어리 [NON_EN]
- 남기는 것: 글자, 문장부호, 나이·성별 표기 (25F)
"""
import html
import re

# ── 마스킹. 순서가 중요: 이메일 → 링크 → u/ → r/ ──
MASKS = [
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[EMAIL]"),
    (re.compile(r"https?://\S+|www\.\S+"), "[URL]"),
    (re.compile(r"(?<![\w/])/?u/[A-Za-z0-9_-]{3,20}\b"), "[USER]"),
    (re.compile(r"(?<![\w/])/?r/[A-Za-z0-9_]{2,21}\b", re.I), "[SUB]"),
]

# ── 문단 단위로 지우는 것 ──
PARA_SPLIT = re.compile(r"\n\s*\n")
TLDR_START = re.compile(r"^\W*tl\s*;?\s*dr\b", re.I)          # 문단이 TL;DR로 시작
TLDR_INLINE = re.compile(r"[ \t]*[(\[*]*\btl\s*;?\s*dr\b.*$", re.I | re.S)  # 문단 중간의 TL;DR부터 끝까지
EDIT_START = re.compile(r"^\W*(?:edit|update|eta)\s*\d*\s*(?:[:\-–—]|\(|$)", re.I)

# ── 마크다운·HTML 흔적 ──
MD_LINK = re.compile(r"\[([^\]]+)\]\((?:https?://)?[^)]+\)")    # [글자](주소) → 글자
MD_HEADING = re.compile(r"(?m)^\s{0,3}#{1,6}\s*")
MD_BULLET = re.compile(r"(?m)^\s*(?:[-*+•]|\d+[.)])\s+")
MD_EMPHASIS = re.compile(r"(\*\*|__|\*|~~)(?=\S)(.+?)(?<=\S)\1")
MD_ESCAPE = re.compile(r"\\([\[\]_*#>~`\\])")
MD_QUOTE = re.compile(r"(?m)^\s*>\s?")
INVISIBLE = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")

# ── 이모지(주요 범위)와 라틴 문자가 아닌 글자 ──
EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U0001F900-\U0001F9FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u20E3]+"
)
NON_LATIN = re.compile(
    "[\u0370-\u03FF\u0400-\u04FF\u0590-\u05FF\u0600-\u06FF\u0900-\u097F\u0E00-\u0E7F"
    "\u3040-\u30FF\u3400-\u4DBF\u4E00-\u9FFF\uAC00-\uD7AF\uFF00-\uFFEF]+"
)
SPACES = re.compile(r"[ \t]+")


def mask(text):
    for pattern, token in MASKS:
        text = pattern.sub(token, text)
    return text


def drop_tldr_edit(text):
    """TL;DR 문단, 문단 중간의 TL;DR 이후, 첫 문단이 아닌 EDIT/UPDATE 문단을 지운다.

    첫 문단은 지우지 않는다: "Update: we broke up…"처럼 글 전체가 후속 글인 경우가 있기 때문.
    반환: (정리된 글, 지운 문단 수)
    """
    paras = PARA_SPLIT.split(text)
    kept, removed = [], 0
    for i, para in enumerate(paras):
        if TLDR_START.match(para) or (i > 0 and EDIT_START.match(para)):
            removed += 1
            continue
        if i > 0 and TLDR_INLINE.search(para):
            para = TLDR_INLINE.sub("", para)
            removed += 1
        kept.append(para)
    return "\n\n".join(kept), removed


def strip_markup(text):
    """마크다운·HTML·이모지·보이지 않는 문자를 지운다. 글자는 남긴다."""
    text = html.unescape(text)
    text = INVISIBLE.sub("", text)
    text = MD_LINK.sub(r"\1", text)
    text = MD_ESCAPE.sub(r"\1", text)
    text = MD_HEADING.sub("", text)
    text = MD_QUOTE.sub("", text)
    text = MD_BULLET.sub("", text)
    text = MD_EMPHASIS.sub(r"\2", text)
    text = EMOJI.sub(" ", text)
    return text


def mark_non_latin(text):
    return NON_LATIN.sub(" [NON_EN] ", text)


def clean_body(text):
    """본문 전체 정제. 반환: (정제된 글, 지운 TL;DR·EDIT 문단 수)"""
    text, removed = drop_tldr_edit(text or "")
    text = strip_markup(text)
    text = mask(text)
    text = mark_non_latin(text)
    lines = [SPACES.sub(" ", line).strip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text, removed


if __name__ == "__main__":
    # 지어낸 예시로 동작 확인: python src/lib/clean_text.py
    cases = [
        ("I was **so** tired 😭 today.", "I was so tired today."),
        ("Check [this](https://x.com/a) &amp; that", "Check this & that"),
        ("my \\[gender\\] thing", "my [gender] thing"),
        ("# Title here\nbody", "Title here\nbody"),
        ("- first item\n- second item", "first item\nsecond item"),
        ("He said 胸がポカポカ to me", "He said [NON_EN] to me"),
        ("Story here.\n\nTL;DR he left.", "Story here."),
        ("Story here. More story. TL;DR: he left.", "Story here. More story. TL;DR: he left."),
        ("Para one.\n\nPara two. tldr he left", "Para one.\n\nPara two."),
        ("Update: we broke up.\n\nMore text.", "Update: we broke up.\n\nMore text."),
        ("Body.\n\nEDIT: thanks everyone!", "Body."),
        ("ask u/John_Doe on r/offmychest", "ask [USER] on [SUB]"),
        ("I (25F) and my bf (27M)", "I (25F) and my bf (27M)"),
    ]
    bad = 0
    for raw, want in cases:
        got, _ = clean_body(raw)
        if got != want:
            bad += 1
            print("X ", repr(raw), "→", repr(got), "| 기대:", repr(want))
    print("모두 통과" if bad == 0 else f"{bad}건 불일치")
