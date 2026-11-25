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
수집(collect.py) → 정제·마스킹·문장 분리(clean.py) → 단서 추출(extract.py)
  → 사실/추측 분류(classify.py) → 평가(evaluate.py)
```

각 단계가 끝나면 `logs/pipeline_counts.csv`에 "몇 개가 들어와서 몇 개가 나갔는지"를 기록한다.
테이블과 칼럼 정의는 [데이터 사전](docs/data_dictionary.md)을 본다.

## 폴더 구조

```
epp_project/
├─ README.md
├─ CLAUDE.md               Claude Code 작업 지침과 현재 상태
├─ requirements.txt
├─ .gitignore              data/ 아래 파일은 커밋하지 않음
├─ .gitattributes          줄바꿈 통일(Windows CRLF 섞임 방지)
├─ .gitmessage             커밋 메시지 템플릿
├─ docs/
│  ├─ data_dictionary.md   테이블·칼럼 정의
│  ├─ decisions.md         결정 기록
│  ├─ collection_protocol.md  수집 절차
│  ├─ labeling_guide.md    라벨링 기준 (3단계)
│  └─ eval_plan.md         평가 지표와 목표치 (5단계 전)
├─ data/                   ⛔ 로컬 전용
│  ├─ raw/                 API 응답 그대로. 수정 금지
│  ├─ interim/             정제 중간 결과
│  └─ processed/           문장·단서·분류(FACT/SPECULATION) 테이블
├─ labels/                 정답 세트(ID와 위치만, 원문 없음)
├─ lexicons/               단서 → 레이블 대응 사전(근거 문헌 포함)
├─ src/                    파이프라인 코드
├─ logs/
│  ├─ pipeline_counts.csv  단계별 행 수
│  └─ iteration_log.md     정규식 개선 로그
├─ notebooks/              탐색용(출력 포함 노트북은 커밋하지 않음)
└─ reports/                최종 보고서
```

## 실행 환경 준비 (Windows)

```powershell
cd epp_project
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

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
