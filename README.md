# 몸과 상황으로 쓴 글에서 감정 이름 찾기

영어데이터처리 수업 개인 프로젝트 · 2026년 2학기

## 한 줄 요약

감정 단어 없이 신체 증상과 상황으로 쓰인 영어 일기형 글에서 정규표현식으로 감정 단서
(감정 단어, 신체 표현, 상황, 부정, 강도)를 추출·구조화하고, 이를 Willcox Feeling Wheel
핵심 6감정 비율로 변환해 추출이 제대로 작동하는지 확인한다.

## 왜 하는가

심리상담에서 감정을 "짜증난다", "마음이 답답하다" 정도로밖에 말하지 못하는 사람이 많다.
상황과 몸의 반응은 자세히 말할 수 있어도, 그 감정에 어떤 이름을 붙여야 할지 모른다.
이 프로젝트는 "숨쉬기가 힘들었다"처럼 몸과 상황을 쓴 글에서 감정의 단서를 찾아
감정 이름으로 연결할 수 있는지 확인한다. 정규표현식으로 단서를 얼마나 정확하게 뽑을 수
있는지가 핵심이고, 감정 비율은 추출 결과를 확인하는 수단이다.

## 파이프라인

```
수집(collect.py) → 정제·마스킹·문장 분리(clean.py) → 단서 추출(extract.py)
  → 감정 매핑(map_wheel.py) → 평가(evaluate.py)
```

각 단계가 끝나면 `logs/pipeline_counts.csv`에 "몇 개가 들어와서 몇 개가 나갔는지"를 기록한다.
테이블과 칼럼 정의는 [데이터 사전](docs/data_dictionary.md)을 본다.

## 폴더 구조

```
epp_project/
├─ README.md
├─ requirements.txt
├─ .gitignore              data/ 아래 파일은 커밋하지 않음
├─ docs/
│  ├─ data_dictionary.md   테이블·칼럼 정의
│  ├─ decisions.md         결정 기록
│  ├─ labeling_guide.md    라벨링 기준 (3단계)
│  └─ eval_plan.md         평가 지표와 목표치 (5단계 전)
├─ data/                   ⛔ 로컬 전용
│  ├─ raw/                 API 응답 그대로. 수정 금지
│  ├─ interim/             정제 중간 결과
│  └─ processed/           문장·단서·감정 테이블
├─ labels/                 정답 세트(ID와 위치만, 원문 없음)
├─ lexicons/               단서 → 감정 대응 사전(근거 문헌 포함)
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

## 진행 상황

| 단계 | 내용 | 상태 |
|---|---|---|
| 0 | GitHub 저장소와 구조 논의 | ✅ 완료 |
| 1 | 설계: 폴더 구조, README, 데이터 사전, 로그 형식 | ✅ 완료 |
| 2 | 파일럿 수집 200개, 직접 읽기용 샘플 | ⏳ 다음 |
| 3 | 라벨링 가이드, 정답 세트(dev 200 / test 100) | |
| 4 | 본 수집 1,000~3,000개, 정제·마스킹 | |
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

- Willcox, G. (1982). The Feeling Wheel: A tool for expanding awareness of emotions and increasing spontaneity and intimacy. *Transactional Analysis Journal, 12*(4), 274–276. https://doi.org/10.1177/036215378201200411
- Nummenmaa, L., Glerean, E., Hari, R., & Hietanen, J. K. (2014). Bodily maps of emotions. *PNAS, 111*(2), 646–651. https://doi.org/10.1073/pnas.1321664111
- Arctic Shift 프로젝트: https://github.com/ArthurHeitmann/arctic_shift
