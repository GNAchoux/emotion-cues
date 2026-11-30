# CLAUDE.md — epp_project 작업 지침

영어데이터처리 수업 개인 프로젝트. 사용자와 Claude가 공동 작업자로 진행한다.
이 파일은 **작업 규칙 + 지금 상태 + 다음 할 일**을 담는다. 근거와 이력은 `docs/decisions.md`(맨 위 요약표 먼저)에 있다.
마지막 갱신: 2026-11-30

---

## 1. 프로젝트

**한 줄**: 사소한 일에서 불필요하게 깊이 생각하는 사람들을 위해, 영어로 쓴 상황 설명 글(Reddit)을 정규표현식으로 절 단위로 나누고,
각 절이 사실(FACT) / 해석·추측(SPECULATION) / 감정(FEELING) / 기타(OTHER) 중 무엇인지 단서로 구분한다.
CBT 사고 기록의 "상황(사실) / 감정 / 자동적 사고(해석)" 칸 구분을 정규식으로 흉내 낼 수 있는지 확인한다.
독심술(타인의 마음 짐작)은 SPECULATION의 하위 태그 `target=MIND`로 따로 집계한다(D-136).

- **평가**: 같은 반 학생 상호평가 Excitement(주제의 흥미·난도) 1~5 + Soundness(수집·처리·분석·**시각화** 완성도) 1~5.
  그림도 코드가 `outputs/figures/`에 만든다(D-147). 교수님은 손편집 여부를 따로 판별한다.
- **도구**: 수업에서 배운 Python과 표준 라이브러리 `re`가 핵심. 외부 라이브러리는 requests, pandas, matplotlib(그림, D-147) 정도만.
- **라벨 정의**: `docs/labeling_guide.md`(현재 v0.5). 절마다 label 1개, SPECULATION이면 target 1개
  (MIND / FUTURE / CAUSE / LABEL / GENERAL / IF / SELF).
- **최종 제출(D-127, D-128, D-131)**: 발표자료(PPT/PDF 파일, 링크 금지), 바로 실행 가능한 코드(저장소를 잠시 Public으로 바꾸고
  `submission` 태그 주소 제출), 데이터는 제출용 스냅샷을 따로 압축. 교수님은 결과를 손으로 편집했는지 판별하고, 직접 돌려 볼 수 있다.

## 2. 작업 방식

- 단계가 끝날 때마다 멈추고, 결과와 다음 단계를 보여준다. 사용자 판단이 필요한 선택은 **추천안과 이유**를 붙여 묻는다.
- 새 요청(특히 각 단계의 첫 요청)은 아래 체크리스트로 먼저 검토하고, 빠진 게 있으면 진행 전에 묻는다.
  1. 이 작업을 하는 이유는? 2. 그 분야 최고 전문가라면 시키지 않은 것 중 뭘 더 할까? 3. 직접 확인할 원본 자료는?
  4. 어떤 방법과 도구가 좋을까? 5. 사용자·Claude의 생각 외에 결과를 검증할 장치는? 6. 대조할 명확한 평가 기준이 있나?
- 데이터 정책·도구 사용법·문헌 같은 사실은 출처를 확인해 링크를 달고, 추측이면 추측이라고 적는다.
- 결정을 내리거나 바꾸면 `docs/decisions.md`에 새 번호로 기록한다(지우지 않고 '대체됨' 표시, 맨 위 요약표도 갱신).
  다음 번호는 **D-153**.
- 칼럼을 추가·변경하면 `docs/data_dictionary.md`를 먼저 고친다.
- 문서와 코드 주석은 한국어, 변수·함수·파일 이름은 영어.
- **커밋**: `타입(스코프): 제목` + 본문 + 바닥글(D-013, `.gitmessage`). 타입은 feat, fix, build, chore, ci, docs, style, refactor,
  test, perf. 바닥글에 `단계:`, `결정:`, `데이터:`, `지표:`. Claude가 직접 커밋해도 되는지는 **먼저 사용자에게 묻는다**(D-004).

## 3. 절대 규칙

- `data/raw/`는 수정하지 않는다. 모든 결과는 원본에서 코드로 다시 만들 수 있어야 한다(D-003, D-128).
- `data/` 아래 원문은 커밋하지 않는다(.gitignore 처리). `annotations/`에는 ID·라벨·내용 지문만 둔다.
  **`note` 칸에 원문을 적지 않는다.** 커밋 전에 `annotations/*.csv`에 원문이 없는지 확인한다.
- `outputs/`는 코드만 만든다(사람이 고치지 않음). 사람이 쓰는 건 `docs/`.
- 게시판 이름을 정답으로 쓰지 않는다(D-007).
- 정규식(절 분리기·추출기·분류기)은 **dev로만** 고친다. test는 6단계에서 **한 번만** 평가한다.
- test에는 Claude 제안 라벨을 넣지 않는다. **Claude는 test 라벨을 보거나 달지 않는다**(D-144).
- 평가 지표·목표치는 추출기 개선을 시작하기 전에 `docs/eval_plan.md`에 적고 커밋 + `eval-plan-locked` 태그(D-010).
  test 라벨링 전에 가이드를 고정하고 `guide-locked` 태그.
- 파일럿 글(`is_pilot=1`)은 test에 넣지 않는다(D-126, `03b`가 자동으로 막음).
- 보고서·발표·GitHub 파일에는 원문을 길게 인용하지 않는다. 자해·자살 언급 글은 `flag_selfharm`으로 표시하고 내용은 공유 결과물에
  내보내지 않는다(로컬 읽기·라벨링 파일에는 경고와 함께 포함, D-134).
- 모든 단계 스크립트는 끝날 때 `src/lib/pipeline_log.py`의 `log_counts()`로 행 수를 기록한다.

## 4. 폴더와 코드

```
src/
  01_check_subreddits.py      게시판 상태 점검(통계만 저장)                         ✅
  02_collect.py               게시판별 목표 문장 수까지 수집(NSFW 제외, run_id pilot-/main-) ✅
  02b_make_reading_sample.py  파일럿 읽기 샘플(파일럿 전용)                          ✅
  02c_make_snapshot.py        제출용 스냅샷(작성자 정보 삭제, D-129)                    ✅
  03_clean.py                 raw → 정제 게시글 → 문장 → 절(내용 지문 포함)            ✅
  03b_make_label_sheet.py     정답 세트 배정·라벨링 시트(--resize, --suggestions)        ✅
  03c_export_labels.py        시트 → annotations/gold_*.csv(원문 없음, checked·source)   ✅
  04_extract.py               단서 추출(정규식 패턴, pattern_id)                        ⬜ 아직 없음
  05_classify.py              절 분류(FACT/SPECULATION/FEELING/OTHER + target)          ⬜
  06_evaluate.py              test 평가 1회, 외부 데이터 검증                           ⬜
  07_figures.py               발표 그림 3장(outputs/logs/ CSV만 읽음, D-152)            ✅
  lib/arctic_api.py           Arctic Shift API(422·429 재시도)
  lib/pipeline_log.py         단계별 행 수 → outputs/logs/pipeline_counts.csv
  lib/text_preview.py         01·02용 미리보기 정규식(본 분류기 아님)
  lib/clean_text.py           본문 정제·마스킹(D-140)   `python src/lib/clean_text.py`로 예시 확인
  lib/segment.py              문장·절 분리(D-138)        `python src/lib/segment.py`로 예시 확인
  lib/privacy.py              스냅샷 필드·봇 판정(D-129)  `python src/lib/privacy.py`로 예시 확인
run_all.py                    전체 실행 진입점           ⬜ 아직 없음
annotations/                  splits.csv, gold_*.csv, suggestions_dev_claude.csv (커밋함)
outputs/logs, outputs/checks  코드가 만든 기록 (커밋함)
docs/                         decisions, data_dictionary, labeling_guide, collection_protocol, notes/, report/
data/raw|interim|processed|snapshot   ⛔ 로컬 전용
```

실행(Windows, 프로젝트 최상위에서, 가상환경 `.venv\Scripts\Activate.ps1`):

```powershell
python src/02_collect.py --run-id main-YYYYMMDD --target 900
python src/03_clean.py --run-ids pilot-20261125 main-YYYYMMDD
python src/03b_make_label_sheet.py --split test --annotator A
python src/03c_export_labels.py --split dev --annotator A
```

## 5. 지금까지 한 일 (요약)

| 단계 | 결과 | 결정 |
|---|---|---|
| 0~1 설계 | Private 저장소, 폴더 구조(코드 `src/` / 결과 `outputs/` / 문서 `docs/`), 데이터 사전, 커밋 규칙 | D-001~D-013, D-133 |
| 주제 변경 | 신체증상 감정 추출 → 사실·추측 분리. 근거: CBT 사고 기록, Fact or Opinion 연습지, 공감 정확도 연구 | D-014, D-110, D-113 |
| 게시판 | relationship_advice, offmychest, TrueOffMyChest, needadvice, socialanxiety(글 내용 기준). AmIOverreacting·AITA·OCD 제외 | D-112, D-115~D-117 |
| 규모·할당 | 전체 문장 1,000+, FACT·SPECULATION 각 300+(절 단위). 게시판별 목표 문장 수 동일(900), 결과는 게시판별로도 보고 | D-123, D-124, D-138 |
| 파일럿 | `pilot-20261125`: 요청 101 → 본문 글 57, NSFW 0, 제거율 44%. 정제 후 글 55 / 문장 797 / 절 1,232 | D-125, D-132, D-140 |
| 라벨 체계 | 4레이블 + 7태그, 절 단위(정규식으로 미리 분리), FACT는 진위가 아니라 서술 형식, 제목은 라벨링 안 함 | D-136~D-139, D-141 |
| 정답 세트 도구 | splits·gold는 ID와 내용 지문(SHA-1 10자리)으로 저장, 규칙이 바뀌면 지문으로 감지 | D-142 |
| dev 검토 | 사용자 41줄 vs Claude 판단 일치 약 65% → 가이드 v0.4 규칙 H~O 추가. 절 분리 개선 후보 S1~S5 | D-143 |
| dev 축소 | 100문장(절 153)으로 줄이기로 함, 나머지 112줄에 Claude 제안 라벨 | D-144 |
| 검증 계획 | 두 번째 사람 라벨러 B를 구한다 + 공개 데이터(Thinking Trap 주, Pang & Lee 보조)로 외부 타당도 | D-145, D-146 |

## 6. 지금 상태 (2026-11-29 밤) ⚠ 먼저 읽기

- **제출용 스냅샷 완료(D-129)**: `data/snapshot/` 글 680개, 작성자 필드 없음. `03_clean.py --source snapshot`으로 재현되며 결과가
  raw와 바이트 단위로 같다. 같은 확인 중 운영체제별 파일 순서 문제를 고침(D-149). 할 일 #11의 스냅샷 부분은 끝남.

- **마감: 발표자료·코드 모두 2026-11-30 23:50**(제출 후 수정 불가). 발표 12-08 오후반 17번, 8분 목표. 구성·일정은
  `docs/report/presentation_plan.md`. B는 못 구함 → kappa 없음, 외부 검증은 Thinking Trap만(D-147).
- 평가 목표치는 보수적 안으로 정함(`eval_plan.md` v0.2). 커밋 + `eval-plan-locked` 태그는 아직.
- **가이드 v0.6 완료(D-148)**: "feel like"+자기 몸·감정 반응 과장 → FEELING(규칙 P), 보지 못한 과거 행동 의심 →
  target `PAST` 신설(규칙 Q, IF와 분리). `src/03c_export_labels.py`의 TARGETS에도 반영함.
- **본 수집 완료**: `main-20261129`, 5곳 모두 `reached_target=True`(요청 579, 문장 추정 4,705).
  `03_clean.py --run-ids pilot-20261125 main-20261129` 재실행 → 글 309개, 문장 5,418개, 절 8,210개. D-123 목표(문장 1,000+,
  FACT·SPECULATION 후보 각 300+) 넉넉히 넘음(결과는 D-123에 적음).
- **04_extract.py·05_classify.py v1 완료**: 정규식 단서 추출 + 판단 순서 분류기(가이드 §3) + 기준선(HEDGE) +
  `--eval-dev`(dev 지표 → `outputs/logs/dev_metrics.csv`, 혼동 행렬 그림 → `outputs/figures/`). dev 41줄(아직 축소 전) 기준
  1차: accuracy 0.293→0.366, SPECULATION_f1 0.000→0.222로 기준선(0.293/0.105)을 넘김. 목표치(F1≥0.55)까지는 많이 남음 —
  거의 다 FACT로 기본 처리되는 게 원인(`docs/notes/iteration_log.md` 반복 1 참고). dev가 153절로 늘면 다시 돌려야 함.
  matplotlib 설치 완료, 혼동 행렬 그림까지 저장됨(`outputs/figures/dev_confusion_20261129_235034.png`, Malgun Gothic으로
  한글 깨짐 고침, `lib/metrics.py`). **#4 완전히 끝남.**
- **A2·A6·A7·A8 완료(2026-11-30 새벽)**: dev는 100문장(절 172개)으로 축소·라벨링 끝났고(`gold_dev_A.csv`, 172행),
  `eval-plan-locked`·`guide-locked` 태그도 이미 달려 있다. test는 161절 라벨링을 사용자가 마치고 `gold_test_A.csv`를
  내보냈다(구조 검증만 Claude가 했다 — D-144상 라벨 내용·분포는 안 봄, note 11줄은 길지만 clause/sentence와 단어 겹침 0·영어
  단어 없음이라 원문 유출은 아닌 것으로 보임, 사용자가 한 번 더 훑어보면 좋음).
- **A5 2차 반복 완료**: dev가 172절로 늘어난 뒤 다시 돌려보니 분류기가 기준선보다도 못했다(accuracy 0.401, SPECULATION_f1
  0.107 < 기준선 0.209) — dev 절의 18.6%에 둥근 아포스트로피(’)가 있어 `I'm`/`don't` 패턴이 전혀 안 걸렸던 게 크게 작용했다.
  `lib/text_preview.normalize_apostrophes()`로 매칭 시점에만 정규화(저장된 clause text·hash는 그대로, D-142 보호)하고,
  MIND·CAUSE·SELF·LABEL·GENERAL·FUTURE·FEELING 패턴을 여러 차례 보강(새 패턴마다 FP 0건 유지 확인) → **최종 accuracy 0.610,
  macro_f1 0.578, SPECULATION_f1 0.621, MIND_recall 0.533 — `eval_plan.md` §4 보수적 안 세 지표(+10%p·≥0.55·≥0.50) 모두 달성**.
  자세한 패턴별 기록은 `docs/notes/iteration_log.md` 반복 2. 남은 FN은 고유명사 주어·한 번뿐인 관용구가 대부분이라 과적합
  위험 때문에 멈췄다(기록에 남김). **#A5 완전히 끝남.**
- **`classifier-frozen` 태그 확인됨**: HEAD(`4a25145`)에 이미 달려 있다. A9의 "사용자 커밋·태그 대기"는 끝났다.
- **06_evaluate.py 작성 완료**: test 1회 평가(기본 실행) + dev 절제 실험(`--ablation`) + Thinking Trap 외부 검증(`--thinking-trap`).
  - **절제 실험**: dev(172절)에서 돌림. `outputs/logs/dev_ablation.csv`. SPEC_MIND·FEELING_WORD·SPEC_SELF 그룹을 빼면
    accuracy·macro_f1이 가장 많이 떨어짐(각각 -0.052/-0.058/-0.047) — 이 세 그룹이 가장 많이 기여함. SPEC_PAST·SPEC_IF·
    FEELING_BODY·OTHER_MARKERS·CLAUSE_INHERIT은 dev에서 변화가 0(사례가 적거나 다른 규칙과 겹침, 과적합은 아니고 커버리지
    부족으로 보임).
  - **Thinking Trap 외부 검증**: `data/external/thinking_traps.jsonl`(Sharma 외 2023)에서 "mind reading"으로 표시된 81문항 중
    23개를 SPECULATION(MIND)으로 잡음(재현율 0.284). 우리 test 목표(≥0.50)보다 낮다 — 분야 차이(치료 교육용 문어체 vs
    Reddit 구어체)로 해석, `docs/decisions.md` D-150에 기록. 저장소 LICENSE.md 확인함(CC BY-NC-ND 4.0, D-145 "라이선스 없음"
    정정).
  - **test 1회 평가 완료**(사용자가 `gold_test_A.csv`의 Excel 숫자 변환 셀을 고친 뒤 재실행): accuracy 0.460, macro_f1 0.245,
    SPECULATION_f1 0.232, MIND_recall 0.154, target_multiclass_acc 0.054 — **기준선(accuracy 0.466, SPECULATION_f1 0.286)
    보다도 못함**. dev(0.610/0.621/0.533, A5)보다 크게 낮고, `eval_plan.md` §4 목표치 세 개 모두 미달. dev 과적합으로 판단해
    분류기(04/05)는 다시 고치지 않기로 했다(D-151 — test를 보고 사후 조정하는 건 train/dev/test 분리 원칙에 어긋남).
    이 결과를 그대로 보고·발표에 쓰고, 원인 분석은 `dev_ablation.csv`로 보완한다. `outputs/logs/test_metrics.csv`,
    `outputs/figures/test_confusion_20261130_113829.png`. **#A9 끝남.**
- `run_all.py` 작성 완료(03~06을 한 번에 실행, 기본은 raw, `--source snapshot`으로 스냅샷 재현). `--source snapshot`으로
  돌려 raw와 같은 수(글 309·문장 5,418·절 8,210)가 나오는 것을 확인함(A10 재현 확인 1차 완료, 아직 "새 폴더"에서는 안 해봄).
- README.md를 05·06·run_all.py·data/external 등 지금 구조에 맞게 갱신함(이전 버전은 "01~03까지 있음"이라고 적혀 있었음).
- `src/__pycache__/`가 남아 있을 수 있다(.gitignore 처리, 지워도 됨).

## 7. 할 일 (마감 역산, D-147)

이전 계획의 할 일 #5(절 분리 개선 S1~S5)와 Pang & Lee 검증, A–B kappa, 시연 영상은 하지 않는다.
**7-1(분석)과 7-2(시각화)를 따로 표로 관리한다**(2026-11-29 밤부터, 사용자 요청) — 분석은 데이터·분류기·평가 코드,
시각화는 `docs/report/presentation_plan.md`의 슬라이드별 그림 제작이다. 시각화는 분석 결과(지표·데이터)가 나와야 그릴 수 있는
것이 많아 분석 진행에 따라 하나씩 풀린다.

### 7-1. 분석(데이터·분류기·평가)

| # | 언제 | 누가 | 할 일 | 상태 |
|---|---|---|---|---|
| A1 | 11/29 | 사용자 | 본 수집 `main-20261129`(5곳 `reached_target=True`) | ✅ 완료 |
| A2 | 11/29 밤 | 사용자 | dev 첫 41줄 고치기(§6) → Excel 저장·닫기 → `--resize 100 --suggestions` → 제안 112줄 확인 → `03c --split dev` | ✅ 완료(172절) |
| A3 | 11/29 밤 | 사용자(VS Code 세션) | 가이드 새 경우 2개 → v0.6, 결정 D-148 | ✅ 완료 |
| A4 | 11/29 밤 | Claude | `03_clean.py --run-ids pilot-20261125 main-20261129` → 규모 확인(D-123) | ✅ 완료 |
| A5 | 11/30 새벽 | Claude | dev 172절로 `04_extract.py`·`05_classify.py` 반복 개선 | ✅ 완료(accuracy 0.610, SPECULATION F1 0.621, MIND재현율 0.533 — 목표 세 지표 모두 달성) |
| A6 | 11/29 ~23:30 | 사용자 | `eval_plan.md`·가이드 커밋 → `eval-plan-locked`, `guide-locked` 태그 | ✅ 완료 |
| A7 | A6 뒤 | Claude | `03b --split test --annotator A` | ✅ 완료 |
| A8 | 11/30 0~2시 | 사용자 | test 라벨링(161절, 분류기 결과 보지 않음) → `03c --split test` | ✅ 완료(`gold_test_A.csv`, 구조 검증만 Claude가 함) |
| A9 | 11/30 오전 | Claude/사용자 | ~~dev로 분류기 반복~~(A5로 완료) → `classifier-frozen` 태그(확인됨) → Claude가 `06_evaluate.py`로 test 1회, dev 절제 실험, Thinking Trap 검증 | ✅ 완료 — test accuracy 0.460(기준선 0.466보다도 못함, 목표 미달, dev 과적합으로 판단, D-151로 재조정 안 함) |
| A10 | 11/30 12~15시 | Claude | 제출 준비: `run_all.py`, README 실행 방법, 제출용 스냅샷(D-129), 새 폴더에서 재현 확인 | ✅ 완료 — `run_all.py`·README, 프로젝트 밖 새 폴더(scratchpad)에 `src`·`annotations`·`data/snapshot`만 복사해 `--source snapshot`으로 돌려 글 309·문장 5,418·절 8,210·dev 절제 실험 수치까지 원본과 똑같음을 확인함 |
| A11 | 11/30 오후 | 사용자 | 커밋 → Public 전환 전 이력 점검 → `submission` 태그, 제출 | 🔲 남음 |

### 7-2. 시각화(발표자료용 그림, `outputs/figures/`, `presentation_plan.md` 슬라이드 번호 기준)

| # | 슬라이드 | 그림 | 필요한 입력 | 상태 |
|---|---|---|---|---|
| V1 | 5 | 수집 깔때기 막대(요청→본문→정제 글 수) | `collect_summary_*.csv`, `pipeline_counts.csv`(이미 있음) | 🔲 남음 |
| V2 | 5 | 게시판별 레이블 비율 누적 막대 | test(또는 임시로 분류기 예측) 라벨 분포 | 🔲 남음(A8·A9 뒤가 정확) |
| V3 | 6 | 파이프라인 흐름도(수집→정제→절→단서→분류) | 없음(구조도) | 🔲 남음 |
| V4 | 7 | 분류기 vs 기준선 막대(연습·처음 보는 데이터 × 정확도·추측 판정 점수) | `dev_metrics.csv`, `test_metrics.csv` | ✅ `fig_slide7_dev_vs_test.png`(07_figures.py, D-152) |
| V5 | 7 | 4×4 혼동 행렬 | `dev_metrics.csv`/`06_evaluate.py` | 🟡 dev용 완료(`dev_confusion_20261129_235034.png`), test용은 A9 뒤 |
| V6 | 8 | MIND 재현율 막대(dev·test·Thinking Trap + 목표선) | test 평가 + Thinking Trap 검증(A9) | ✅ `fig_slide8_mind_recall.png` |
| V7 | 9 | dev 반복별 정확도 꺾은선 | `dev_metrics.csv` 반복 기록(1회차 있음, 더 쌓여야 함) | 🟡 데이터 쌓이는 중 |
| V8 | 10 | 규칙 그룹 절제 실험 막대 | `dev_ablation.csv` | ✅ `fig_slide10_ablation.png` |
| V9 | 10 | 시연 출력 캡처(사고 기록 초안 화면) | 분류기 완성 + 시연 스크립트(A9 뒤) | 🔲 남음 |

## 8. 결정이 필요한 것

- (해결, 11/30) Claude가 직접 git 커밋을 해도 되는지 → **사용자가 직접 커밋한다**. Claude는 06_evaluate.py·run_all.py·
  README·문서 변경분을 작업 트리에 그대로 두고 커밋하지 않는다.

## 9. 알아 둘 기술 사항

- Arctic Shift API: 응답 `{"data": [...]}`. `subreddit`, `after`/`before`(YYYY-MM-DD), `limit`, `sort`, `over_18=false` 동작 확인.
  `fields`에 `is_self` 등을 넣으면 오류가 나서 쓰지 않는다. 바쁠 때 422("Timeout. Maybe slow down a bit")가 자주 나며 재시도로 해결된다.
  파일럿 속도는 요청당 평균 9.5초.
- 시트 CSV는 Excel용 UTF-8(BOM). Excel에서 저장할 때 형식을 **CSV UTF-8**로 유지한다.
- `03c`는 label에 F/S/E/O(숫자 0도 OTHER)와 전체 이름을 받는다. SPECULATION에는 target 필수.
- 문장·절 ID는 위치로 정해진다. 정제·분리 규칙을 바꾸면 내용 지문(`sentence_hash`, `clause_hash`)으로 바뀐 것을 찾는다(D-142).

## 10. 참고 문헌

- Beck(1976) *Cognitive Therapy and the Emotional Disorders*; Padesky(1983) 7칸 사고 기록 — 2차 출처로 확인, 원문 미열람(D-110)
- Therapist Aid / Choosing Therapy "Fact or Opinion" 연습지, CCI "Thought Diary", Psychology Tools "Thought Records"(가이드 §출처)
- Eyal, Steffel & Epley(2018) *JPSP* 114(4) — 상대 입장 되어 보기는 정확도를 못 높임 / Ickes 공감 정확도(D-113)
- Clark & Wells(1995) 사회불안 인지 모형 / Roemer, Molina & Borkovec(1997) 걱정 내용(권·쪽수 원문 대조 필요)
- Hyland(1998), CoNLL-2010(Farkas 외), BioScope(Vincze 외 2008) — 추측 표현 범주(D-111)
- Sharma 외(2023) ACL, Thinking Trap 데이터 https://github.com/behavioral-data/Cognitive-Reframing — 라이선스 파일 없음, 인용 요청(D-145)
- Pang & Lee(2004) Subjectivity v1.0 https://www.cs.cornell.edu/people/pabo/movie-review-data/
- Arctic Shift https://github.com/ArthurHeitmann/arctic_shift
