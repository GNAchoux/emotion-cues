# 개선 로그

정규식(절 분리기와 5단계 추출기)을 **dev 세트로만** 고치면서, 반복할 때마다 한 항목씩 추가한다.
test 세트 결과는 이 파일에 적지 않는다(6단계에서 한 번만 평가).

## 작성 형식

| 반복 | 날짜 | 단서 유형 | 놓친 표현 / 잘못 잡은 표현 | 원인 | 고친 패턴(pattern_id) | 정밀도 전→후 | 재현율 전→후 |
|---|---|---|---|---|---|---|---|
| 예시 | 2026-12-01 | MIND | *he's obviously done with me* 놓침 | 추측 단서(maybe 등)만 보고 확신 표현을 안 봄 | MIND_CERTAIN_01: 타인 주어 + `(obviously\|clearly)` 추가 | 0.82→0.80 | 0.61→0.70 |

- 표현은 원문 전체가 아니라 단서 부분만 짧게 적거나, 비슷한 문장을 지어서 적는다.
- 절 분리기를 고친 경우 "단서 유형"에 `SPLIT`이라 쓰고, 지표 칸에는 dev의 `bad_split` 비율 변화를 적는다.
- 정밀도가 떨어지고 재현율이 오른 경우처럼 득실이 엇갈리면, 채택 여부와 이유를 아래 메모에 남긴다.

## 기록

| 반복 | 날짜 | 단서 유형 | 놓친 표현 / 잘못 잡은 표현 | 원인 | 고친 패턴(pattern_id) | 정밀도 전→후 | 재현율 전→후 |
|---|---|---|---|---|---|---|---|
| 1 | 2026-11-29 | FEELING | *Pisses me off.*(주어 생략형), *I get so awkward* 놓침 | 감정 단어 앞에 `I'm/I am/I felt/I feel`만 받고 `I get/got`과 주어 없는 조각은 안 봄 | FEEL_WORD_01(동사 확장), FEEL_WORD_02(주어 없는 "pissed off" 등 추가) | - | 0.00→0.22(SPECULATION_f1 기준, 아래 메모) |
| 1 | 2026-11-29 | LABEL | *It's horrible but...* 놓침 | 평가어 목록에 horrible이 없었음 | SPEC_LABEL_01 | - | - |
| 1 | 2026-11-29 | SPLIT(규칙 I) | *On the phone and in person*(동사 없는 조각)이 FACT로 기본 처리됨 | 가이드 규칙 I(동사 없는 조각 → 앞 절과 같은 레이블)를 안 구현했음 | 05_classify.py에 `RULE_I_INHERIT_PREV` 추가(같은 문장 안에서 단서 없고 동사 없는 조각은 앞 절 레이블 상속) | - | - |

- **반복 1 요약(dev 41줄, 지문 불일치로 건너뛴 절 0개)**: accuracy 0.293→0.366, macro_f1 0.115→0.228, SPECULATION_f1 0.000→0.222,
  기준선(HEDGE) accuracy 0.293 macro_f1 0.136 — 이번 반복으로 기준선을 넘었다. 그래도 `eval_plan.md` 목표치(SPECULATION F1 ≥ 0.55)에는
  많이 못 미친다. 거의 모든 절이 아무 단서도 안 걸려 FACT로 기본 처리되는 게 가장 큰 원인 — 패턴이 가이드의 지어낸 예시 위주라
  실제 글의 표현(비속어, 줄임말, 일상 어휘)을 많이 놓친다. 다음 반복에서 다룰 것:
  - dev 41줄 중 3·4·5·9·17·35·38번은 사용자가 다시 볼 예정(D-143)이라 **이번에는 일부러 안 맞췄다** — 그 줄의 지금 레이블에
    패턴을 맞추면 나중에 레이블이 바뀔 때 다시 틀어진다.
  - MIND 재현율이 아직 0 — dev에 MIND 사례가 있는지, 있다면 어떤 표현인지부터 확인해야 한다.
  - `03b --resize 100`으로 dev가 153절로 늘어나면 더 다양한 사례로 다시 돌려야 한다(지금 41절은 너무 작아 숫자가 들쭉날쭉함).

## 절 분리 개선 후보 (dev 첫 41줄, 2026-11-29)

아직 고치지 않았다. dev 라벨링을 마친 뒤 `bad_split` 사례를 모아 한 번에 고치고, 위 표에 기록한다.
고치면 내용 지문이 바뀐 절만 다시 라벨링한다(D-142).

| 후보 | 지어낸 예시 | 지금 결과 | 원인 |
|---|---|---|---|
| S1 쉼표나 공백만으로 이어진 문장 | *I got home we texted a bit, I changed jobs, we hung out again.* | 한 절 | 접속사 없이 쉼표·공백으로 이은 문장(콤마 스플라이스)을 못 나눔 |
| S2 목적을 나타내는 so that | *at school, so that I get picked more and I'm not ignored* | 조각 4개 | so·and 규칙이 목적절 안에서도 자름 |
| S3 앞 절 전체를 받는 , which | *She called me selfish, which made me furious.* | 한 절 | 관계절은 안 나누기로 했는데, 앞 절 전체를 받는 which는 독립된 절에 가까움 |
| S4 명사구 앞의 and | *I talked to her and my teacher* | 두 절 | 주어 목록에 my가 있어 명사구도 절로 봄 |
| S5 시간 부사 since | *the book, which I've since returned* | 두 절 | 원인의 since와 시간의 since를 구분 못 함 |

## 메모
