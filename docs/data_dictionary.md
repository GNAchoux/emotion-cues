# 데이터 사전

이 프로젝트에서 만드는 모든 테이블과 칼럼의 정의다.
칼럼을 추가하거나 바꾸면 이 문서를 먼저 고치고, 그 이유를 `docs/decisions.md`에 남긴다.

- **표기**: `(추측)`은 아직 실제 데이터로 확인하지 않은 내용이다. ①은 파일럿(D-132)으로 확인을 마쳤다.
- **⚠ ④~⑦은 옛 주제(감정 추출) 기준으로 쓴 초안이다.** 3단계에서 FACT/SPECULATION 체계로 다시 정의한다.
- **GitHub 업로드**: ⛔ = 원문 포함, 로컬에만 보관 / ✅ = 원문 없음, 커밋 가능

## 데이터 흐름 한눈에 보기

```
[Arctic Shift API]
      │  src/02_collect.py  (NSFW 제외 조건으로 요청)
      ▼
① data/raw/posts_{subreddit}_{run_id}.jsonl        ⛔ 받은 그대로, 수정 금지
      │  src/03_clean.py  (봇·삭제글·중복·비영어·짧은 글 제거, 마스킹)  ← 아직 없음
      ▼
② data/interim/posts_clean.csv                     ⛔ 게시글 1행
      │  src/03_clean.py  (문장 분리)
      ▼
③ data/processed/sentences.csv                     ⛔ 문장 1행
      │  src/04_extract.py (정규식)                 ← 아직 없음
      ▼
④ data/processed/clues.csv                         ⛔ 단서 1행
      │  src/05_classify.py                         ← 아직 없음
      ▼
⑤ data/processed/sentence_labels.csv               ✅ 문장별 FACT/SPECULATION 판정(원문 없음)

⑥ annotations/gold_*.csv                           ✅ 사람이 단 정답(ID·위치만)
⑦ annotations/cue_lexicon.csv                      ✅ 단서 → 레이블 대응 사전
⑧ outputs/logs/pipeline_counts.csv                 ✅ 단계별 행 수
⑨ outputs/logs/collect_manifest_{run_id}.csv       ✅ 수집 요청 내역
   outputs/logs/collect_summary_{run_id}.csv       ✅ 게시판별 수집 요약
⑩ outputs/checks/subreddit_check_{날짜}.csv        ✅ 게시판 상태 점검 통계
```

## 공통 규칙

| 항목 | 규칙 |
|---|---|
| 문자 인코딩 | UTF-8 |
| 시각 | 원본은 Unix 초(`created_utc`), 가공 후에는 UTC 기준 ISO 8601(`2026-03-14T09:30:00Z`) |
| 마스킹 토큰 | 사용자명 `[USER]`, 게시판 언급 `[SUB]`, 링크 `[URL]`, 이메일 `[EMAIL]` |
| 레이블 이름 | `FACT`, `SPECULATION`(제3 레이블은 D-107에서 결정) |
| 게시판 이름 | 표본을 고르는 데만 쓰고, **정답으로 쓰지 않는다**(순환 논리 방지, D-007) |

---

## ① raw 게시글 — `data/raw/posts_{subreddit}_{run_id}.jsonl` ⛔

API가 돌려준 게시글 JSON을 한 줄에 하나씩 **가공 없이** 저장한다. 이 파일은 절대 수정하지 않는다.
글 하나에 필드가 106개 있다(파일럿 D-132 기준). 아래는 이후 단계에서 쓸 필드만 정리한 것이며, 모두 실제 데이터에서 확인했다.

| 필드 | 자료형 | 설명 | 사용처 |
|---|---|---|---|
| `id` | str | Reddit 게시글 고유 ID(예: `1abc2de`) | 모든 테이블의 기준 키 |
| `subreddit` | str | 게시판 이름 | 표본 균형 확인 |
| `author` | str | 작성자 이름 | 봇·삭제 계정 거르기에만 쓰고 ②부터는 버림 |
| `created_utc` | int | 작성 시각(Unix 초) | 기간 필터 |
| `title` | str | 제목 | 본문과 합쳐 분석 |
| `selftext` | str | 본문. 삭제되면 `[deleted]`/`[removed]` | 분석 대상 |
| `score` | int | 추천 점수 | 참고용 |
| `num_comments` | int | 댓글 수 | 참고용 |
| `over_18` | bool | 성인 글 표시 | 수집 단계에서 제외(D-125). raw에는 모두 false |
| `is_self` | bool | 본문 글이면 true, 링크·이미지 글이면 false | 글 종류 판정 |
| `post_hint`, `is_gallery`, `url` | str/bool/str | 이미지·갤러리·외부 링크 여부 | 글 종류 판정 |
| `removed_by_category` | str | 삭제된 이유(관리자, 작성자 등). 삭제 안 됐으면 null | 삭제 글 판정 |

## ② 정제된 게시글 — `data/interim/posts_clean.csv` ⛔

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `post_id` | str | ①의 `id` |
| `subreddit` | str | 게시판 이름 |
| `created_at` | str | ISO 8601(UTC) |
| `text_masked` | str | `title` + 빈 줄 + `selftext`를 합친 뒤 마스킹한 글 |
| `n_chars` | int | `text_masked` 글자 수 |
| `flag_selfharm` | bool | 자해·자살 언급 표시. 분석에는 포함하되, 원문은 보고서·샘플 출력에 노출하지 않는다 |

제거된 글은 이 파일에 남기지 않고, 이유별 개수만 `outputs/logs/pipeline_counts.csv`의 `drop_reason`에 적는다.

| 제거 이유(drop_reason 표기) | 기준(초안, 파일럿 후 확정) |
|---|---|
| `deleted` | 본문이 `[deleted]`, `[removed]`, 빈 문자열 |
| `bot` | 작성자 이름이 `AutoModerator` 또는 `bot`으로 끝남 |
| `nsfw` | `over_18`이 true(수집 단계에서 이미 제외하므로 보통 0개, D-125) |
| `dup` | 마스킹 후 본문이 완전히 같은 글(먼저 쓴 글만 남김) |
| `non_english` | 영어 알파벳 비율이 기준 미만(정규식으로 계산) |
| `too_short` | 글자 수가 기준 미만 |

## ③ 문장 — `data/processed/sentences.csv` ⛔

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `sentence_id` | str | `{post_id}_{sent_idx:03d}` (예: `1abc2de_004`) |
| `post_id` | str | ②의 `post_id` |
| `sent_idx` | int | 글 안에서 문장 순서(0부터) |
| `text` | str | 문장(마스킹된 상태) |
| `n_tokens` | int | 공백 기준 단어 수 |
| `flag_selfharm` | bool | ②에서 물려받음 |
| `split` | str | `dev` / `test` / `none`. 3단계에서 한 번 정하면 바꾸지 않는다 |

## ④ 단서 — `data/processed/clues.csv` ⛔

정규식이 찾은 단서 하나가 한 행이다. 한 문장에서 단서가 여러 개 나올 수 있다.

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `clue_id` | str | `{sentence_id}_{k:02d}` |
| `sentence_id` | str | ③의 `sentence_id` |
| `clue_type` | str | `EMO_WORD`(감정 단어), `BODY`(신체 표현), `SITUATION`(상황), `NEG`(부정), `INTENSITY`(강도) |
| `span_text` | str | 매칭된 부분 |
| `start`, `end` | int | 문장 안에서의 문자 위치(`re.Match.span()` 값) |
| `pattern_id` | str | 매칭한 정규식의 이름(예: `BODY_CHEST_01`). 개선 로그와 연결된다 |
| `negated` | bool | 앞에 부정어가 걸려 의미가 뒤집혔는지 |
| `intensity` | float | 강도 가중치(기본 1.0) |

## ⑤ 문장별 판정 — `data/processed/sentence_labels.csv` ✅ (옛 주제 초안: 감정 비율)

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `sentence_id` | str | ③의 `sentence_id` |
| `mad` … `peaceful` | float | 6개 칼럼. 합이 1.0(단서가 없으면 모두 0) |
| `n_clues` | int | 감정으로 이어진 단서 수 |

## ⑥ 정답 세트 — `annotations/gold_{split}_{annotator}.csv` ✅

원문 없이 ID와 위치만 저장해서 GitHub에 올릴 수 있게 한다. 내용은 ③과 합쳐서 본다.

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `sentence_id` | str | ③의 `sentence_id` |
| `annotator` | str | `A`(본인), `B`(두 번째 라벨러) |
| `clue_type` | str | ④와 같은 값. 단서가 없는 문장은 `NONE` 한 행 |
| `start`, `end` | int | 단서 위치 |
| `core_emotion` | str | 사람이 판단한 핵심 감정(6개 중 하나 또는 `none`) |
| `note` | str | 애매했던 이유(선택) |

## ⑦ 단서→레이블 사전 — `annotations/cue_lexicon.csv` ✅

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `pattern_id` | str | ④의 `pattern_id` |
| `example` | str | 직접 지어낸 짧은 예시(원문 인용 금지) |
| `core_emotion` | str | 핵심 감정 |
| `sub_emotion` | str | Feeling Wheel 하위 감정(선택) |
| `weight` | float | 기여 가중치 |
| `source` | str | 근거 문헌. 근거가 없으면 `author_judgment`라고 명시 |

## ⑧ 단계별 행 수 — `outputs/logs/pipeline_counts.csv` ✅

`src/lib/pipeline_log.py`의 `log_counts()`가 자동으로 한 줄씩 추가한다.

| 칼럼 | 설명 |
|---|---|
| `run_id` | 실행 묶음 이름(예: `pilot-20261125`) |
| `timestamp` | 기록 시각(ISO 8601, 시간대 포함) |
| `stage` | `번호_동사_대상` 형식(예: `1_collect_posts`, `2_drop_dup`, `3_split_sentences`) |
| `script` | 실행한 파일 |
| `input_rows` / `output_rows` / `dropped` | 들어온 수 / 나간 수 / 차이. 수집 단계는 요청한 수 / 받은 수. 문장 분리처럼 행이 늘어나는 단계는 `dropped`를 비운다 |
| `drop_reason` | 빠진 이유와 개수(예: `deleted 21; bot 3`) |
| `params` | 주요 설정값(예: `min_chars=200`) |
| `git_commit` | 실행 당시 코드 버전 |

보고서의 "단계별 개수 표"는 이 파일을 그대로 집계해서 만든다.

## ⑨ 수집 기록 — `outputs/logs/collect_manifest_{run_id}.csv`, `collect_summary_{run_id}.csv` ✅

`src/02_collect.py`가 만든다. 원문은 없다.

| 파일 | 칼럼 |
|---|---|
| manifest(요청 1회 = 1행) | `run_id`, `subreddit`, `pass`(asc/desc), `window_after`, `window_before`, `limit`, `received`, `new_unique`, `request_url`, `requested_at` |
| summary(게시판 1개 = 1행) | `run_id`, `subreddit`, `target_sentences`, `k_per_window`, `requested`, `received`, `unique_posts`, `text_posts`, `est_sentences`, `est_hedge_sentences`, `reached_target` |

`est_`로 시작하는 값은 `src/lib/text_preview.py`의 미리보기 정규식으로 센 추정치다.

## ⑩ 게시판 점검 — `outputs/checks/subreddit_check_{날짜}.csv` ✅

`src/01_check_subreddits.py`가 만든다. 칼럼 뜻은 `docs/collection_protocol.md`의 P1 표를 본다.

