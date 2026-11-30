# 데이터 사전

이 프로젝트에서 만드는 모든 테이블과 칼럼의 정의다.
칼럼을 추가하거나 바꾸면 이 문서를 먼저 고치고, 그 이유를 `docs/decisions.md`에 남긴다.

- **표기**: `(추측)`은 아직 실제 데이터로 확인하지 않은 내용이다. ①은 파일럿(D-132)으로 확인을 마쳤다.
- **GitHub 업로드**: ⛔ = 원문 포함, 로컬에만 보관 / ✅ = 원문 없음, 커밋 가능

## 데이터 흐름 한눈에 보기

```
[Arctic Shift API]
      │  src/02_collect.py  (NSFW 제외 조건으로 요청)
      ▼
① data/raw/posts_{subreddit}_{run_id}.jsonl        ⛔ 받은 그대로, 수정 금지
      │  src/03_clean.py  (글 거르기, 정제·마스킹)
      ▼
② data/interim/posts_clean.csv                     ⛔ 게시글 1행
      │  src/03_clean.py  (문장 분리, src/lib/segment.py)
      ▼
③ data/processed/sentences.csv                     ⛔ 문장 1행
      │  src/03_clean.py  (절 분리, src/lib/segment.py)
      ▼
④ data/processed/clauses.csv                       ⛔ 절 1행 = 라벨링·분류 단위
      │  src/03b_make_label_sheet.py → (사람이 라벨) → src/03c_export_labels.py
      ▼
⑤ annotations/splits.csv, annotations/gold_{split}_{annotator}.csv   ✅ ID와 라벨만(원문 없음)

④ → src/04_extract.py(단서 추출, ⑥) → src/05_classify.py(분류, ⑦) → src/06_evaluate.py(⑤와 비교)   ← 06만 아직 없음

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
| 마스킹 토큰 | 사용자명 `[USER]`, 게시판 언급 `[SUB]`, 링크 `[URL]`, 이메일 `[EMAIL]`, 라틴 문자가 아닌 글자 `[NON_EN]` |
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
| `author` | str | 작성자 이름 | 봇·삭제 계정 거르기에만 쓰고 ②부터는 버림. 제출용 스냅샷에서는 지우고 `author_is_bot`만 남김(D-129) |
| `created_utc` | int | 작성 시각(Unix 초) | 기간 필터 |
| `title` | str | 제목 | 본문과 합쳐 분석 |
| `selftext` | str | 본문. 삭제되면 `[deleted]`/`[removed]` | 분석 대상 |
| `score` | int | 추천 점수 | 참고용 |
| `num_comments` | int | 댓글 수 | 참고용 |
| `over_18` | bool | 성인 글 표시 | 수집 단계에서 제외(D-125). raw에는 모두 false |
| `is_self` | bool | 본문 글이면 true, 링크·이미지 글이면 false | 글 종류 판정 |
| `post_hint`, `is_gallery`, `url` | str/bool/str | 이미지·갤러리·외부 링크 여부 | 글 종류 판정 |
| `removed_by_category` | str | 삭제된 이유(관리자, 작성자 등). 삭제 안 됐으면 null | 삭제 글 판정 |

## ①-s 제출용 스냅샷 — `data/snapshot/posts_{subreddit}_{run_id}.jsonl` (D-129)

`src/02c_make_snapshot.py`가 ① raw에서 만든다. 교수님께 압축해 내는 데이터이며 GitHub에는 올리지 않는다(D-002).
raw와 줄 수·순서가 같고, 아래 필드만 남긴다. **작성자 관련 필드(`author`, `author_fullname`, `author_flair_*` 등)는 모두 지운다.**
`03_clean.py --source snapshot`으로 읽으면 raw로 돌린 것과 같은 ②~④가 나온다(스크립트가 끝날 때 대조해 확인한다).

| 필드 | 자료형 | 설명 |
|---|---|---|
| `id`, `subreddit`, `created_utc`, `title`, `selftext`, `over_18` | — | ① raw와 같음 |
| `is_self`, `removed_by_category`, `is_gallery`, `post_hint`, `url` | — | ① raw와 같음. 글 종류(텍스트/이미지/링크/삭제) 판정(`post_kind`)에만 쓴다. raw에 없던 필드는 넣지 않는다 |
| `author_is_bot` | bool | `author`가 봇 패턴(`AutoModerator`, `…bot`)에 맞는지. `03_clean.py`의 봇 거르기에 `author` 대신 쓴다 |

- 남는 위험: `id`와 본문으로 원 게시글을 찾을 수 있다. `id`는 정답 세트가 참조하므로 지울 수 없다(보고서 한계에 적는다).
- 본문 속 다른 사용자 이름(`u/…`)은 수집 시점 기준 0건이었다(2026-11-29 확인). ② 단계에서 `[USER]`로 마스킹한다.

## ② 정제된 게시글 — `data/interim/posts_clean.csv` ⛔

`src/03_clean.py`가 만든다. 정제 기준은 D-140, 제목은 라벨링 대상이 아니다(D-141).

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `post_id` | str | ①의 `id` |
| `run_id` | str | 처음 이 글을 받은 수집 실행 |
| `is_pilot` | 0/1 | 파일럿에서 받은 글이면 1. test 세트에서 뺀다(D-126) |
| `subreddit` | str | 게시판 이름(정답으로 쓰지 않음, D-007) |
| `created_at` | str | ISO 8601(UTC) |
| `title_masked` | str | 마스킹한 제목. 게시글 정보로만 보관 |
| `text_clean` | str | 정제한 본문(아래 처리 후) |
| `n_chars` | int | `text_clean` 글자 수 |
| `flag_selfharm` | 0/1 | 제목·본문에 자해·자살 언급이 있으면 1(D-008, D-134) |

**본문 정제 순서**(`src/lib/clean_text.py`): TL;DR 문단과 첫 문단이 아닌 EDIT/UPDATE 문단 삭제 → HTML 기호 풀기 →
마크다운 링크·이스케이프·제목·인용·목록 기호·강조 기호 삭제 → 이모지 삭제 → 이메일·링크·`u/`·`r/` 마스킹 →
라틴 문자가 아닌 글자 덩어리를 `[NON_EN]`으로 → 공백 정리.

**글을 빼는 이유**(`drop_reason` 표기):

| 표기 | 기준 |
|---|---|
| `nontext` | 지워진 글(`[deleted]`/`[removed]`/삭제 표시), 본문 없는 이미지·링크 글 |
| `bot` | 작성자 이름이 `AutoModerator`이거나 `bot`으로 끝남 |
| `nsfw` | `over_18`이 true(수집 단계에서 이미 빼므로 보통 0, D-125) |
| `short` | 정제 후 본문이 200자 미만 |
| `dup_text` | 정제 후 본문이 다른 글과 완전히 같음(먼저 나온 글만 남김) |

## ③ 문장 — `data/processed/sentences.csv` ⛔

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `sentence_id` | str | `{post_id}_{sent_idx:03d}` (예: `1abc2de_004`) |
| `post_id` | str | ②의 `post_id` |
| `sent_idx` | int | 글 안에서 문장 순서(0부터) |
| `text` | str | 문장 |
| `sentence_hash` | str | 문장 내용의 지문(SHA-1 앞 10자리). 규칙이 바뀌어 같은 ID의 내용이 달라졌는지 확인용 |
| `n_words` | int | 공백 기준 단어 수 |
| `is_pilot`, `subreddit`, `flag_selfharm` | | ②에서 물려받음 |

문장 분리 규칙(`split_sentences`): 줄바꿈은 경계, 단 이음말·쉼표로 끝난 줄은 다음 줄과 이음 / `! ?` 뒤와 `.` 뒤에서
나누되 약어(Mr., Dr., e.g., etc. 등)와 소문자가 이어지는 말줄임표는 나누지 않음 / 단어 3개 미만 조각 버림 /
`[NON_EN]`이 영어 단어보다 많은 문장 버림.

## ④ 절 — `data/processed/clauses.csv` ⛔

라벨링과 분류의 단위다(D-138).

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `clause_id` | str | `{sentence_id}_c{clause_idx}` (예: `1abc2de_004_c1`) |
| `sentence_id`, `post_id` | str | ③·②의 ID |
| `clause_idx` | int | 문장 안에서 절 순서(0부터) |
| `text` | str | 절 |
| `clause_hash` | str | 절 내용의 지문. 절 분리 규칙이 바뀌면 같은 ID라도 값이 달라진다 |
| `n_words` | int | 공백 기준 단어 수 |
| `is_pilot`, `subreddit` | | ③에서 물려받음 |

절 분리 규칙은 `src/lib/segment.py` 맨 위 설명과 `docs/labeling_guide.md` §1을 본다.

## ⑤ 정답 세트 — `annotations/` ✅

원문 없이 ID와 라벨만 저장해서 GitHub에 올릴 수 있다. 내용은 ③·④와 합쳐서 본다.

| 파일 | 칼럼 | 설명 |
|---|---|---|
| `splits.csv` | `sentence_id`, `sentence_hash`, `split` | 문장이 dev/test 중 어디에 배정됐는지. 한 번 배정하면 바꾸지 않는다 |
| `gold_{split}_{annotator}.csv` | `clause_id`, `clause_hash`, `annotator`, `source`, `label`, `target`, `bad_split`, `note` | 라벨러별 라벨. `source`는 A(직접) / A_accepted(제안 수락) / A_edited(제안 수정). 값의 뜻은 `docs/labeling_guide.md` §5 |
| `suggestions_dev_claude.csv` | `clause_id`, `clause_hash`, `suggested_by`, `label`, `target` | dev 전용 Claude 제안 라벨(D-144). 정답이 아니다 |

- 라벨링 시트 `data/interim/label_sheet_{split}_{annotator}.csv`(⛔ 원문 포함, Excel용 UTF-8 BOM)에서 `03c`로 내보낸다.
- `note`에는 원문을 옮겨 적지 않는다.
- `clause_hash`가 지금의 ④와 다르면, 절 분리 규칙이 바뀌어 그 라벨이 가리키는 내용이 달라진 것이다(평가 전에 확인).

## ⑥ 단서 — `data/processed/cues.csv` ⛔

`04_extract.py`가 만든다. 절 하나에 단서가 여러 개 걸리면 여러 줄, 하나도 안 걸리면 행이 없다(05가 FACT 기본값으로 처리).

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `clause_id` | str | ④의 ID |
| `pattern_id` | str | 걸린 정규식 이름(예: `SPEC_MIND_01`). `docs/notes/iteration_log.md`에서 이 이름으로 고친 내용을 찾는다 |
| `category` | str | `OTHER_*`(메타·주소·계획·막막함) / `SPEC_*`(target 이름을 딴 추측 단서) / `FEELING_*`(단어·몸의 감각·"feel like" 관용구) / `QUESTION`(절 끝 물음표) |
| `cue_text` | str | 정규식이 걸린 부분(원문 조각) |

패턴 목록과 우선순위는 `src/04_extract.py` 맨 위 설명과 `docs/labeling_guide.md` §2·§4를 본다.

## ⑦ 분류 결과 — `data/processed/predictions.csv` ⛔

`05_classify.py`가 ⑥을 보고 라벨링 가이드 §3 판단 순서대로 정한 결과다. 사람이 단 정답이 아니다(비교는 `--eval-dev`, `06_evaluate.py`가 한다).

| 칼럼 | 자료형 | 설명 |
|---|---|---|
| `clause_id` | str | ④의 ID |
| `label` | str | FACT / SPECULATION / FEELING / OTHER |
| `target` | str | SPECULATION일 때만. 여러 단서가 걸리면 MIND > PAST > FUTURE > CAUSE > SELF > LABEL > GENERAL > IF 순으로 하나만 고름 |
| `rule_id` | str | 어떤 규칙으로 정했는지(`RULE_SPECULATION_CUE`, `RULE_FEELING_CUE`, `RULE_I_INHERIT_PREV`(동사 없는 조각, 가이드 규칙 I) 등) |
| `baseline_label` | str | 기준선(`text_preview.HEDGE`만으로 SPECULATION/FACT 예측, `docs/eval_plan.md` §3) |

- `05_classify.py --eval-dev`: ⑤의 `gold_dev_A.csv`와 비교해 `outputs/logs/dev_metrics.csv`에 지표를 한 줄 추가하고,
  `outputs/figures/dev_confusion_{시각}.png`에 혼동 행렬을 그린다(matplotlib 필요).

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

## ⑪ 평가 결과 — `06_evaluate.py` ✅

| 파일 | 언제 | 칼럼 |
|---|---|---|
| `outputs/logs/test_metrics.csv` | 기본 실행(test 1회, D-010) | `timestamp`, `n_eval`, `model`(classifier/baseline), `accuracy`, `macro_f1`, `speculation_f1`, `mind_recall`, `target_multiclass_acc`, `meets_accuracy_gain10`·`meets_speculation_f1_055`·`meets_mind_recall_050`(`eval_plan.md` §4 보수적 안 달성 여부) |
| `outputs/figures/test_confusion_{시각}.png` | 기본 실행 | test 4×4 혼동 행렬 |
| `outputs/logs/dev_ablation.csv` | `--ablation`(dev만, 여러 번 가능) | `group`(절제한 규칙 그룹, `06_evaluate.py`의 `ABLATION_GROUPS`+`CLAUSE_INHERIT`), `accuracy`, `macro_f1`, `speculation_f1`, `mind_recall`, `delta_accuracy`·`delta_macro_f1`(전체 모델과의 차이) |
| `outputs/logs/thinking_trap_validation.csv` | `--thinking-trap`(공개 데이터, 여러 번 가능) | `n_mindreading`, `n_detected_as_mind`, `mind_recall`, `source`(D-150) |

`data/external/thinking_traps.jsonl`은 Thinking Trap 원본(D-145, D-150)을 내려받은 로컬 캐시다. `data/` 아래라 커밋하지 않는다.

## ⑫ 발표용 그림 — `07_figures.py` ✅

`outputs/logs/`의 CSV만 읽고(정답·원문은 안 읽음) 같은 이름으로 덮어쓴다. 새 칼럼은 없다(D-152).

| 파일 | 입력 | 내용 |
|---|---|---|
| `outputs/figures/fig_slide7_dev_vs_test.png` | `dev_metrics.csv` 마지막 `iteration`, `test_metrics.csv` 마지막 `timestamp`(각 classifier·baseline) | 정확도·추측 판정 점수(`speculation_f1`), 연습/처음 보는 데이터 × 우리 규칙/기준선 |
| `outputs/figures/fig_slide8_mind_recall.png` | 위 두 파일의 `mind_recall` + `thinking_trap_validation.csv` 마지막 행(`mind_recall`, `n_mindreading`) | 독심술을 잡아낸 비율 3개 + 목표 50% 선 |
| `outputs/figures/fig_slide10_ablation.png` | `dev_ablation.csv`에서 `delta_accuracy`≠0인 묶음 | 정확도 변화(%p), 많이 떨어지는 순 |
| `outputs/demo/demo_output.txt` | `08_demo.py` 안의 지어낸 문장(데이터 안 읽음) | 절마다 레이블·target·판단 규칙·pattern_id·기준선 레이블(9·10번 장 시연 확인용) |

`pipeline_counts.csv`에는 `stage=7_make_figures`로 남는다(`input_rows`=읽은 CSV 행 수, `output_rows`=그림 3장, `params`에 쓴 시각·글꼴).

