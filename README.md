# 사실과 추측 분리하기

영어데이터처리 수업 개인 프로젝트 · 2026년 2학기

## 한 줄 요약

사소한 일에서 불필요하게 깊이 생각하는 사람들을 위해, 영어로 쓴 상황 설명 글에서
정규표현식으로 단서를 추출해 각 문장이 사실(FACT)인지 추측(SPECULATION)인지 구분한다.

## 왜 하는가

걱정이 많은 사람은 "팀원이 발표 중에 나에게 핀잔을 줬다"(사실)와 "날 싫어하는 것 같다"
(추측)를 뒤섞어 말하는 경우가 많다. 인지행동치료(CBT)의 사고 기록(thought record)/인지
재구성(cognitive restructuring)은 상황 → 자동적 사고 → 그 근거(evidence for/against) →
균형 잡힌 대안적 사고 순으로 바로 이 둘을 가려내고, 추측이 사실에 비춰 타당한지 되짚어보게
한다. 목표는 긍정적 사고로 바꿔치기가 아니라 **정확성**이다(출처는 아래 참고 문헌 참고,
2차 출처 기준이며 Beck·Padesky 원출처는 아직 직접 확인 전).
이 프로젝트는 그 첫 단계인 사실/추측 분리를 정규표현식 단서로 흉내 낼 수 있는지 확인한다.
정규표현식으로 단서를 얼마나 정확하게 뽑을 수 있는지가 핵심이고, FACT/SPECULATION 분류는
추출 결과를 확인하는 수단이다.

사실·추측과 무관한 감정·욕구 표현 문장(예: 자해·자살 언급)을 어떻게 처리할지는 아직
정하지 않았다(결정 보류 중, [결정 기록](docs/decisions.md) D-107).

## 파이프라인

```
01 게시판 점검 → 02 수집 → 03 정제·마스킹·문장 분리 → 04 단서 추출
  → 05 사실/추측 분류 → 06 평가
```

`src/` 안의 실행 스크립트는 이 순서대로 번호가 붙어 있다(지금은 01~03까지 있음). `02b_`, `03b_`처럼 글자가 붙은 것은 그 단계의 보조 도구다.
각 단계가 끝나면 `outputs/logs/pipeline_counts.csv`에 "몇 개가 들어와서 몇 개가 나갔는지"를 기록한다.
테이블과 칼럼 정의는 [데이터 사전](docs/data_dictionary.md)을 본다.

## 폴더 구조

폴더 이름만 보고 **누가 만든 파일인지** 알 수 있게 나눴다. `outputs/`는 코드가 만들고 사람이 고치지 않으며,
`docs/`는 사람이 쓴다.

```
epp_project/
├─ README.md                  프로젝트 소개·실행 방법
├─ requirements.txt
├─ CLAUDE.md                  Claude Code 작업 지침과 현재 상태
├─ .gitignore / .gitattributes / .gitmessage
│
├─ src/                       코드
│  ├─ 01_check_subreddits.py  게시판 상태 점검
│  ├─ 02_collect.py           수집
│  ├─ 02b_make_reading_sample.py  파일럿 읽기 샘플(파일럿 전용)
│  ├─ 03_clean.py             정제 → 문장 → 절
│  ├─ 03b_make_label_sheet.py 정답 세트 배정과 라벨링 시트
│  ├─ 03c_export_labels.py    라벨링 시트 → 원문 없는 정답 파일
│  └─ lib/                    공통 모듈(직접 실행하지 않음)
│     ├─ arctic_api.py        Arctic Shift API 호출
│     ├─ pipeline_log.py      단계별 행 수 기록
│     ├─ text_preview.py      점검·수집용 미리보기 정규식
│     ├─ clean_text.py        본문 정제·마스킹
│     └─ segment.py           문장 분리·절 분리
│
├─ outputs/                   코드가 만든 결과 — 손으로 고치지 않음
│  ├─ logs/                   행 수 기록, 수집 요청 내역(manifest), 수집 요약
│  └─ checks/                 게시판 점검 결과
│
├─ docs/                      사람이 쓰는 문서
│  ├─ decisions.md            결정 기록(맨 위에 현재 유효한 결정 요약)
│  ├─ labeling_guide.md       라벨 정의·판단 규칙·시트 쓰는 법
│  ├─ data_dictionary.md      테이블·칼럼 정의
│  ├─ collection_protocol.md  수집 절차
│  ├─ notes/                  작업 기록(정규식 개선 로그, 파일럿 읽기 메모)
│  └─ report/                 보고서 초안
│
├─ annotations/               정답 세트 배정과 라벨(원문 없이 ID·라벨만) — 커밋함
│
└─ data/                      ⛔ GitHub에 올리지 않음
   ├─ raw/                    API 응답 그대로. 수정 금지
   ├─ interim/                정제 중간 결과
   ├─ processed/              문장·단서·분류 테이블
   └─ snapshot/               제출용 데이터(작성자 정보 제거)
```

## 실행 환경 준비 (Windows)

```powershell
cd epp_project
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

활성화할 때 "스크립트를 실행할 수 없다"는 오류가 나면, 먼저
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`를 실행한다(현재 창에만 적용).

## 실행 방법

프로젝트 최상위 폴더에서 실행한다.

```powershell
python src/01_check_subreddits.py                                  # 게시판 상태 점검(원문 저장 안 함)
python src/02_collect.py --run-id pilot-YYYYMMDD --target 150       # 파일럿 수집
python src/02b_make_reading_sample.py                              # 파일럿 읽기 샘플(로컬 전용 출력)
python src/03_clean.py --run-ids pilot-YYYYMMDD main-YYYYMMDD     # 정제 → 문장 → 절
python src/03b_make_label_sheet.py --split dev --annotator A       # 라벨링 시트(로컬 전용)
python src/03c_export_labels.py --split dev --annotator A         # 라벨 → annotations/
python src/02_collect.py --run-id main-YYYYMMDD --target 900        # 본 수집
```

- `--run-id`는 `pilot-` 또는 `main-`으로 시작해야 하고, 같은 run_id로 다시 실행하면 거부한다(raw 덮어쓰기 방지).
- Arctic Shift 서버가 바쁘면 422("Timeout. Maybe slow down a bit")가 나는데, 자동으로 다시 시도한다.

## 커밋 규칙

[Git 커밋 메시지 규칙(velog @chojs28)](https://velog.io/@chojs28/Git-%EC%BB%A4%EB%B0%8B-%EB%A9%94%EC%8B%9C%EC%A7%80-%EA%B7%9C%EC%B9%99)을 따르고, 스코프와 바닥글만 이 프로젝트에 맞게 정했다.
처음 한 번 아래 명령을 실행하면 커밋할 때 `.gitmessage` 템플릿이 열린다.

```powershell
git config commit.template .gitmessage
```

```
타입(스코프): 제목

본문

바닥글
```

- **헤더(필수)**: 50자 이내, 마침표 없음, 명령형("추가", "수정"). 영문으로 시작하면 첫 글자는 대문자.
- **본문(선택)**: 한 줄 72자 이내. "어떻게"보다 "무엇을, 왜" 바꿨는지 쓴다.
- **바닥글(선택)**: 참고 정보. 이 프로젝트에서는 `단계:`, `결정:`, `데이터:`, `지표:`, `resolves: #이슈번호`를 쓴다.

| 타입 | 쓰는 경우 |
|---|---|
| `feat` | 새 기능(새 스크립트, 새 정규식 패턴) |
| `fix` | 버그 수정(잘못 잡거나 놓치는 패턴 수정 포함) |
| `build` | `requirements.txt` 등 의존성 변경 |
| `chore` | 기타 자잘한 변경(.gitignore, 로그·manifest·라벨 파일 추가) |
| `ci` | CI 설정 변경 |
| `docs` | 문서 수정(README, docs/, 보고서) |
| `style` | 동작이 같은 코드 서식 변경 |
| `refactor` | 동작이 같은 코드 구조 개선 |
| `test` | 테스트 코드 추가·수정 |
| `perf` | 성능 개선 |

스코프: `collect`, `clean`, `extract`, `map`, `eval`, `labels`, `lexicon`, `data`, `log`, `docs`, `config`

예:

```
fix(extract): BODY_CHEST_01이 was/is를 놓치는 문제 수정

"my chest was tight"처럼 be동사로 쓴 신체 표현을 놓쳤다.
felt만 허용하던 동사 자리에 was, is를 추가했다.

단계: 5
지표: dev 정밀도 0.82→0.80, 재현율 0.61→0.70
```

- 커밋 전에 `data/` 원문 파일이 스테이징에 없는지 확인한다.
- VS Code 입력창에 템플릿이 자동으로 채워지지 않으면, 위 형식을 보고 직접 쓴다.

## 진행 상황

| 단계 | 내용 | 상태 |
|---|---|---|
| 0 | GitHub 저장소와 구조 논의 | ✅ 완료 |
| 1 | 설계: 폴더 구조, README, 데이터 사전, 로그 형식 | ✅ 완료 |
| 2 | 파일럿: 게시판 점검 → 200개 수집 → 직접 읽기 ([절차](docs/collection_protocol.md)) | ⏳ 진행 중 |
| 3 | 라벨링 가이드, 정답 세트(dev 200 / test 100) | |
| 4 | 본 수집(학습 문장 1,000개 이상), 정제·마스킹 | |
| 5 | 정규식 추출기 개선(dev 세트만 사용) | |
| 6 | test 세트로 한 번만 평가 | |
| 7 | 보고서 | |

## 평가 원칙

- 정규식은 **dev 세트로만** 고치고, test 세트로는 마지막에 한 번만 평가한다.
- 평가 지표와 목표치는 추출기 개선을 시작하기 전에 `docs/eval_plan.md`에 적어 둔다.
- 정답은 사람이 단 라벨로만 정한다. 게시판 이름은 정답으로 쓰지 않는다.
- 두 사람이 test 세트를 따로 라벨링해 일치도(Cohen's kappa)를 잰다.

## 데이터와 윤리

- 출처: Reddit 공개 게시글을 보관하는 [Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift) 아카이브.
- 사용자명, 게시판 언급, 링크, 이메일은 정규표현식으로 마스킹한다.
- 원문은 GitHub에 올리지 않고, 보고서에도 길게 인용하지 않는다.
- 자해·자살 언급 글은 표시만 하고 내용은 노출하지 않는다.
- 결정 이유는 [결정 기록](docs/decisions.md)에 있다.

## 참고 문헌

- NHS, "Thought record". https://www.nhs.uk/every-mind-matters/mental-wellbeing-tips/self-help-cbt-techniques/thought-record (2차 출처)
- Psychology Tools, "Thought Records in CBT: 10 Things Therapists Need To Know". https://www.psychologytools.com/articles/thought-records-in-cbt-10-things-therapists-need-to-know (2차 출처, Padesky의 7칸 사고 기록 소개)
- Beck, Padesky의 원출처(사고 기록/인지 재구성)는 아직 직접 확인하지 못했다 — 다음 단계에서 확인 예정.
- Arctic Shift 프로젝트: https://github.com/ArthurHeitmann/arctic_shift
- (이전 주제였던 Willcox Feeling Wheel·Nummenmaa 신체 지도 문헌은 더 이상 쓰지 않는다. 기록은 [결정 기록](docs/decisions.md) D-014 참고.)
