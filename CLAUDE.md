# CLAUDE.md — epp_project 작업 지침

영어데이터처리 수업 개인 프로젝트. 사용자와 Claude가 공동 작업자로 진행한다.
자세한 내용은 README.md, docs/ 아래 문서를 먼저 읽는다.

## 프로젝트 한 줄
사소한 일에서 불필요하게 깊이 생각하는 사람들을 위해, 영어로 쓴 상황 설명 글(Reddit)에서
정규표현식으로 단서를 추출해 각 문장이 사실(FACT)인지 추측(SPECULATION)인지 구분한다.
CBT 사고 기록(thought record)의 "사실/자동적 사고 분리" 단계를 정규식으로 흉내 낼 수 있는지 확인한다.
(2026-11-25 주제 변경. 이전 주제: 신체증상 기반 Willcox Feeling Wheel 6감정 추출. docs/decisions.md D-014 참고.)

- 평가: 아이디어와 완성도. 시각화·UI는 평가하지 않음.
- 핵심 도구: 수업에서 배운 Python과 표준 라이브러리 `re`. 외부 라이브러리는 requests, pandas 정도만.

## 진행 방식
- 단계(0~7)가 끝날 때마다 멈추고, 결과와 다음 단계를 보여준다.
- 사용자 판단이 필요한 선택은 추천안과 이유를 붙여 물어본다.
- 데이터 정책·도구 사용법·문헌 같은 사실은 출처를 확인해 링크를 달고, 추측이면 추측이라고 표시한다.
- 결정을 내리거나 바꾸면 docs/decisions.md에 기록한다(기존 항목은 지우지 않고 '대체됨' 표시).
- 칼럼을 추가·변경하면 docs/data_dictionary.md를 먼저 고친다.
- 문서와 코드 주석은 한국어, 변수·함수·파일 이름은 영어.
- 사용자의 새 요청(특히 각 단계의 첫 요청)을 받으면 아래 체크리스트로 먼저 구조화해서 검토하고,
  빠진 내용이 있으면 진행 전에 사용자에게 질의한다:
  1. 이 작업을 하는 이유가 무엇일까?
  2. [관련 분야]의 최고 전문가라면, 사용자가 시키지 않은 것 중 뭘 더 할까?
  3. 직접 확인해야 할 원본 자료는 무엇일까?
  4. [요청 작업]을 진행하려면, 어떤 방법과 도구를 쓰는 것이 좋을까?
  5. 사용자와 Claude의 생각 외에, 결과를 검증하기 위한 장치는 무엇이 있을까?
  6. 명확한 평가 기준이 존재하고 그것과 대조할 수 있나?

## 절대 규칙
- `data/raw/`는 수정하지 않는다. 모든 가공은 원본에서 다시 만들 수 있어야 한다.
- `data/` 아래 원문은 커밋하지 않는다(.gitignore 처리됨). 저장소는 Private.
- 게시판 이름을 감정 정답으로 쓰지 않는다(순환 논리 방지).
- 정규식은 dev 세트로만 고친다. test 세트는 6단계에서 한 번만 평가한다.
- 평가 지표·목표치는 5단계 시작 전에 docs/eval_plan.md에 적고 커밋 + `eval-plan-locked` 태그.
- 원문은 보고서·샘플 출력에 길게 인용하지 않는다. 자해·자살 언급 글은 `flag_selfharm`으로 표시만 하고 내용은 출력하지 않는다.
- 모든 단계 스크립트는 끝날 때 `src/pipeline_log.py`의 `log_counts()`로 행 수를 기록한다.
  (수집: 요청 수→받은 수 / 거르기: 들어온 수→남은 수 / 문장 분리처럼 늘어나는 단계: expands=True)

## 커밋
- 형식 `타입(스코프): 제목` + 본문 + 바닥글(D-013, README '커밋 규칙', .gitmessage 참고).
  타입: feat, fix, build, chore, ci, docs, style, refactor, test, perf.
  제목 50자 이내·마침표 없음·명령형, 본문 72자 줄바꿈·무엇과 왜, 바닥글에 단계·결정·데이터·지표.
- D-004: 이전 세션에서는 작업 환경 제약 때문에 사용자가 VS Code에서 직접 커밋하기로 했다.
  Claude Code에서 Claude가 커밋해도 되는지는 사용자에게 먼저 확인한다.

## 현재 상태 (2026-11-25 기준)
- 완료: 0단계(GitHub Private 저장소, 구조 논의) — 주제 변경(D-014)으로 일부 재논의함(인프라는 유지 확정)
- 1단계 자료(README, 데이터 사전, 결정 기록, 로그 형식, 커밋 템플릿)는 인프라 부분은 유지, 주제 관련 부분(한 줄
  요약, 왜 하는가, 파이프라인)은 README.md·CLAUDE.md에서 이미 갱신함. docs/data_dictionary.md의 ④~⑦
  (clue_type, core_emotion, cue_emotion_map 등)은 옛 주제(EMO_WORD/BODY/SITUATION/NEG/INTENSITY, 6감정)
  기준이라 아직 안 고침 — D-107(제3 레이블), D-108(카운팅 단위) 확정 후 3단계에서 다시 짠다.
- 2단계 파일럿은 보류: 게시판 후보를 새 주제에 맞게 다시 찾아야 한다(D-106).
- 만들어 둔 코드 (주제 무관, 재사용 가능)
  - src/pipeline_log.py: 단계별 행 수 기록(테스트 완료)
  - src/arctic_api.py: Arctic Shift `/api/posts/search` 호출, 429 시 X-RateLimit-Reset만큼 대기 후 재시도
  - src/check_subreddits.py: 게시판 적합성 점검 로직(통계만 logs/에 저장, 원문 저장 안 함) — 점검 기준 문구는
    감정 관련이라 새 주제에 맞게 손볼 필요 있음
  - ⚠ 위 두 파일은 가짜 데이터로만 테스트함. 파라미터 이름(subreddit, after, before, limit, sort, fields)과
    응답 형태({"data": [...]}), limit 최댓값은 실제 API로 확인되지 않았음.
- 아직 없는 것: src/collect.py, src/make_reading_sample.py, src/classify.py(사실/추측 분류, 옛 map_wheel.py 대체)
- 참고: src/__pycache__/는 이전 세션의 컴파일 흔적(.gitignore 처리됨, 지워도 됨)

## 보류 중인 결정 (docs/decisions.md)
- D-106 새 주제에 맞는 게시판 후보: "사소한 일 과잉사고" 글이 많은 곳(예: r/AmIOverreacting, r/OCD,
  r/overthinkers — 추측, 점검 전) 다시 탐색.
- D-107 사실/추측과 무관한 감정·욕구 표현 문장(예: 자해 언급) 처리: 추천은 제3 레이블(FEELING/OTHER) +
  flag_selfharm은 레이블과 독립된 별도 플래그.
- D-108 "학습 문장 1,000개 이상"(D-012)을 세는 단위: D-105 취지(단서 1개 이상 + 레이블마다 최소 개수)를
  FACT/SPECULATION(및 D-107의 제3 레이블) 기준으로 재정의.

## 다음 할 일
1. CBT 사고 기록 원출처(Beck, Padesky)를 직접 확인하고, hedge/speculation 탐지 관련 NLP 문헌(BioScope,
   CoNLL-2010 hedge task 등 — 아직 확인 전, 추측)을 조사해 단서 카테고리를 확정한다.
2. D-106용 게시판 후보를 새로 정하고 `src/check_subreddits.py`로 점검(점검 기준 문구를 새 주제에 맞게 수정).
3. 점검 결과로 게시판 확정 → D-106 기록 업데이트.
4. D-107(제3 레이블), D-108(카운팅 단위)을 라벨링 가이드 작성 시점에 사용자와 확정.
5. collect.py 작성·실행 → P3 검증 → 데이터 사전 갱신 → 샘플 생성 → docs/pilot_notes.md 작성.

## 참고 문헌·출처
- NHS, "Thought record". https://www.nhs.uk/every-mind-matters/mental-wellbeing-tips/self-help-cbt-techniques/thought-record (2차 출처)
- Psychology Tools, "Thought Records in CBT: 10 Things Therapists Need To Know". https://www.psychologytools.com/articles/thought-records-in-cbt-10-things-therapists-need-to-know (2차 출처, Padesky 7칸 사고 기록)
- Beck·Padesky 원출처는 아직 직접 확인 전.
- Arctic Shift: https://github.com/ArthurHeitmann/arctic_shift
- (이전 주제의 Willcox Feeling Wheel·Nummenmaa 문헌은 더 이상 쓰지 않음. docs/decisions.md D-014 참고.)
