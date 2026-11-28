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

## 최종 제출 요건 (D-127, D-128)
- 필수: 발표자료(PPT/PDF), **바로 실행 가능한 코드**. 선택: 데이터, 실행 동영상.
- 교수님은 결과를 손으로 편집했는지 판별하고, 흥미로운 주제는 직접 돌려 본다.
- 그래서: 모든 결과는 코드로만 생성(outputs/ 아래 수동 편집 금지, 사람이 쓰는 건 docs/), 최종 진입점 `python run_all.py`,
  제출 데이터 스냅샷으로 오프라인 재현 가능하게, 시드 고정·상대 경로·Windows에서 확인.
- 제출 데이터의 개인정보 처리 방식은 D-129(보류, 추천: author 지운 제출용 스냅샷).
- 제출 방법(D-131): 코드는 저장소를 잠시 Public으로 바꿔 `submission` 태그 주소로 제출, 데이터는 제출용 스냅샷을
  따로 압축. 발표자료만 링크 금지(PPT/PDF 파일). Public 전환 전 이력에 원문·작성자 이름 없는지 점검.

## 절대 규칙
- `data/raw/`는 수정하지 않는다. 모든 가공은 원본에서 다시 만들 수 있어야 한다.
- `data/` 아래 원문은 커밋하지 않는다(.gitignore 처리됨). 저장소는 Private.
- 게시판 이름을 감정 정답으로 쓰지 않는다(순환 논리 방지).
- 정규식은 dev 세트로만 고친다. test 세트는 6단계에서 한 번만 평가한다.
- 평가 지표·목표치는 5단계 시작 전에 docs/eval_plan.md에 적고 커밋 + `eval-plan-locked` 태그.
- 원문은 보고서·샘플 출력에 길게 인용하지 않는다. 자해·자살 언급 글은 `flag_selfharm`으로 표시만 하고 내용은 출력하지 않는다.
- 모든 단계 스크립트는 끝날 때 `src/lib/pipeline_log.py`의 `log_counts()`로 행 수를 기록한다.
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
- 2단계 파일럿 진행 중: D-106 게시판 후보 7곳 제안함(미점검). 수집 출처는 Arctic Shift/Reddit 그대로
  유지하기로 확정(D-109) — 바뀐 건 게시판 목록뿐.
- 만들어 둔 코드 (주제 무관, 재사용 가능)
  - src/lib/pipeline_log.py: 단계별 행 수 기록 → outputs/logs/pipeline_counts.csv
  - src/lib/arctic_api.py: Arctic Shift `/api/posts/search` 호출, 429 시 X-RateLimit-Reset만큼 대기 후 재시도
  - src/lib/text_preview.py: 01·02가 같이 쓰는 미리보기 정규식(post_kind, HEDGE, OTHER_PERSON 등)
  - src/01_check_subreddits.py: P1 게시판 상태 점검(2026-11-25 새 주제용으로 개편). 기본 대상은 D-117의 5곳,
    기간은 1년 전~30일 전. 지표: 제거율, 이미지·링크 비율, 본문 길이, 추측 단서 문장 비율, 타인 언급 문장 비율,
    D-113 미리보기(타인 언급 문장 vs 아닌 문장의 추측 단서 비율), 자해 언급 비율. fields를 지정하지 않음.
    가짜 데이터와 정규식 단위 사례로 확인함. 실제 API 실행은 아직.
  - 실제 API 확인(2026-11-25, 브라우저 조회): 응답 형태 {"data": [...]} 맞음. subreddit, before(YYYY-MM-DD),
    limit, sort=desc, fields 동작 확인. fields=id,subreddit,author,created_utc,title,selftext,over_18은
    정상. 단 fields에 is_self·removed_by_category·link_flair_text 등을 넣으면 클라이언트 오류가 남(어느 필드가
    원인인지는 미확인) → 그래서 01_check_subreddits.py와 02_collect.py는 fields를 쓰지 않음. limit 최댓값은 아직 미확인.
  - 관찰(표본 작음, 참고용): r/AmIOverreacting 한 달 전 글 20개 중 11개가 [removed], 3개가 이미지 글.
    게시판별 제거율·이미지 비율을 점검 지표에 꼭 넣어야 함.
- src/02_collect.py: 목표 문장 수까지 수집(D-124), NSFW 요청 단계 제외(D-125), run_id pilot-/main- 구분(D-126).
  모의 테스트 완료, 실제 실행 전.
- src/02b_make_reading_sample.py: P4 읽기 샘플(파일럿 전용). 2026-11-28 실행 완료(D-135).
- 아직 없는 것: 03_clean, 04_extract, 05_classify, 06_evaluate, run_all.py
- 참고: src/__pycache__/는 이전 세션의 컴파일 흔적(.gitignore 처리됨, 지워도 됨)

## 보류 중인 결정 (docs/decisions.md)
- (확정) D-117 수집 게시판 5곳: r/relationship_advice, r/offmychest, r/TrueOffMyChest, r/needadvice,
  r/socialanxiety. 선정 기준은 글 내용(타인의 마음에 대한 추측, D-115). 제외: r/AmIOverreacting(이미지,
  D-112), r/AmItheAsshole(규칙이 형식을 강제, D-116), r/OCD(추측 대상이 자기 침투사고, D-115).
- (확정) D-113 가설과 근거, D-118 독심술 초점 → 실험 배경 초안 docs/report/background_draft.md
- D-119 FACT는 진위가 아니라 서술 형식으로 정의(제안, 3단계에서 확정).
- D-107 사실/추측과 무관한 감정·욕구 표현 문장(예: 자해 언급) 처리: 추천은 제3 레이블(FEELING/OTHER) +
  flag_selfharm은 레이블과 독립된 별도 플래그.
- D-108 "학습 문장 1,000개 이상"(D-012)을 세는 단위: D-105 취지(단서 1개 이상 + 레이블마다 최소 개수)를
  FACT/SPECULATION(및 D-107의 제3 레이블) 기준으로 재정의.

## 다음 할 일
1. (완료) P1 실행 → 결과와 해석은 decisions.md D-120. D-113 미리보기는 차이가 작아 가설을 지지한다고 말할 수 없음.
2. (확정) D-123 규모(전체 1,000+ / FACT·SPEC 후보 각 300+), D-124 문장 수 균등 할당(성격까지 없애지는 못함을
   보고서에 명시), D-125 NSFW 수집 단계 제외, D-126 파일럿 글은 test 제외.
3. (완료) 파일럿 수집 pilot-20261125, P3 검증(D-132). 폴더 구조 정리(D-133).
   (완료) P4 읽기 샘플 생성(D-135), 자해 언급 글은 로컬 샘플에만 경고와 함께 포함(D-134).
   다음: 사용자가 data/interim/pilot_reading_sample.md를 읽고 docs/notes/pilot_notes.md(양식 있음) 작성 → P6.
4. (진행 중, D-110·D-111) 문헌 조사 남은 일: ⓐ Beck·Padesky 원문 열람, ⓑ FACT 쪽 단서 조사,
   ⓒ Reddit 캐주얼 추측 표현 보강(P5 읽기 메모 이후).
5. D-107(제3 레이블), D-119(FACT 정의)를 3단계 라벨링 가이드 작성 시 확정.

## 커밋 상태
- `git status` 기준 현재 미커밋 상태인 파일: CLAUDE.md(참고문헌·다음할일 갱신), docs/decisions.md
  (D-110·D-111 추가), docs/collection_protocol.md(이전 세션 수정분). README.md, .gitattributes,
  .gitmessage는 커밋됨. 2026-11-25 저녁 구조 정리(D-133)로 src/·logs/·reports/ 파일이 옮겨졌으니 다음 커밋에서
  이동(rename)으로 함께 커밋해야 함.
  사용자가 VS Code에서 직접 커밋하기로 함(D-004).
- Claude가 제안했던 7개 커밋 분류안(시기별: 인프라/1단계 마무리/2단계 코드/오늘 주제 변경)은 참고용으로
  대화 기록에만 남아 있고 문서화하지 않았다. 다음 세션에서 필요하면 다시 설명 가능.

## 참고 문헌·출처
- NHS, "Thought record". https://www.nhs.uk/every-mind-matters/mental-wellbeing-tips/self-help-cbt-techniques/thought-record (2차 출처)
- Psychology Tools, "Thought Records in CBT: 10 Things Therapists Need To Know". https://www.psychologytools.com/articles/thought-records-in-cbt-10-things-therapists-need-to-know (2차 출처, Padesky 7칸 사고 기록)
- Beck, A. T. (1976). *Cognitive Therapy and the Emotional Disorders*. International Universities Press.
  Padesky, C. A. (1983). "7-Column Thought Record." Center for Cognitive Therapy. 원출처 서지는 확인했으나
  원문은 아직 직접 열람하지 못함(docs/decisions.md D-110).
- Hyland, K. (1998). *Hedging in Scientific Research Articles*. John Benjamins.
  Farkas, R. et al. (2010). "The CoNLL-2010 Shared Task: Hedge Detection." https://aclanthology.org/W10-3001/
  Vincze, V. et al. (2008). "The BioScope corpus." *BMC Bioinformatics*. — 추측(SPECULATION) 단서 카테고리
  후보 조사, 원문 미열람 부분 있음(docs/decisions.md D-111).
- Arctic Shift: https://github.com/ArthurHeitmann/arctic_shift
- (이전 주제의 Willcox Feeling Wheel·Nummenmaa 문헌은 더 이상 쓰지 않음. docs/decisions.md D-014 참고.)
