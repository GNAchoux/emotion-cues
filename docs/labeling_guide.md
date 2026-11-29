# 라벨링 가이드 v0.6 (초안)

> 상태: **초안**. 핵심 선택 4가지는 정했다(D-136~D-139). 남은 `[결정 필요]`는 dev 라벨링을 하며 정한다.
> test 세트 라벨링을 시작하기 전에 버전을 고정하고 커밋·태그한다(D-010). 고정 뒤에는 dev에서만 고친다.

## 0. 왜 이렇게 나누는가

CBT 사고 기록(thought record)은 한 사건을 칸별로 나눠 적게 한다. 상황 칸에는 "카메라가 기록하듯 사실만" 적고,
감정은 따로 적고, 그때 떠오른 생각(자동적 사고)을 따로 적는다. CBT의 "사실 또는 의견(Fact or Opinion)" 연습지는
사실을 "확인할 수 있고 누구나 동의할 수 있는 진술"로, 의견을 "사실에 대한 개인의 해석"으로 구분한다.

이 가이드의 레이블은 사고 기록의 칸에 맞춰 정했다.

| 사고 기록의 칸 | 이 프로젝트의 레이블 |
|---|---|
| 상황(사실만) | `FACT` |
| 감정·몸의 감각 | `FEELING` |
| 자동적 사고(해석·추측) | `SPECULATION` |
| (해당 없음) 질문, 조언 요청, 인사 등 | `OTHER` |

**진위는 판단하지 않는다(D-119).** 지어낸 이야기라도 "그가 문을 쾅 닫았다"는 FACT 형식의 문장이다.

## 1. 라벨링 단위: 절(clause)

- **절 하나에 레이블 하나**(D-138). 파일럿 샘플에서 두 절 이상인 문장이 44%였다. 문장 하나에 레이블 하나를 달면
  "사실 + 추측"이 섞인 문장을 제대로 나눌 수 없다.
- 절은 사람이 나누지 않는다. `src/lib/segment.py`의 정규식이 미리 나눈 결과에 라벨만 단다.
  두 라벨러가 같은 경계로 라벨을 달아야 일치도를 잴 수 있기 때문이다.
- **나누는 곳**: 세미콜론·대시, because / but / since / although / though / which means / that's why 앞,
  쉼표 뒤나 주어 앞의 so, 주어 앞의 and, 주어 앞의 when / after / before / while / until.
- **나누지 않는 곳**: 생각을 감싸는 말과 그 내용(*I think he hates me*, *I feel like she's lying*),
  조건문 전체(*If I bring it up, she'll leave*), 관계절(*the guy who texted me*).
- 잘못 나뉜 절은 경계를 고치지 말고 `bad_split=1`로 표시한 뒤 **라벨도 반드시 내용대로 단다**. 이 사례로 정규식을 고친다.
- `bad_split=1`은 **그 절의 경계가 틀렸을 때만** 적는다. 나눠야 할 곳이 안 나뉘었거나(한 절에 문장이 여러 개), 나누면 안 되는 곳에서 나뉜 경우다. "and + 주어"로 시작하는 독립된 절처럼 제대로 나뉜 절은 0이다.
- 파일럿 샘플 기준 문장 657개 → 절 1,063개(문장당 1.62개).
- 단어 3개 미만인 조각, 영어가 아닌 문장, 이모지만 있는 줄, EDIT/UPDATE/TL;DR 머리말은 정제 단계에서 빠지므로
  라벨링하지 않는다(§6). 다만 절로 나눈 뒤 3단어 미만이 된 절(*so I left*)은 남기고 라벨을 단다.

## 2. 레이블 정의

### FACT — 카메라나 녹음기에 담길 수 있는 것

- 행동, 사건, 일어난 일: *She cancelled our plans an hour before.*
- 누가 한 말(직접·간접 인용). 말의 내용이 참인지는 묻지 않는다: *He said he was busy.*
- 시간·장소·수량·관계 같은 배경: *We've been together for three years.*
- 글쓴이 자신의 행동과 경험(꿈, 기억 포함): *I cancelled the interview again.*

### SPECULATION — 관찰할 수 없는 것에 대한 해석·짐작·판단 (D-136)

**확신하는 말투여도 SPECULATION이다.** *clearly*, *obviously*, *I know he…* 같은 표현이 붙어도 관찰할 수 없는
내용이면 추측이다. 추측 단서(maybe, I think)가 있는지로 정하지 않는다.

하위 태그(`target`)로 무엇에 대한 추측인지 함께 적는다. 독심술은 `MIND`로 따로 셀 수 있다(D-118).

| target | 뜻 | 지어낸 예시 |
|---|---|---|
| `MIND` | 다른 사람의 생각·감정·의도 | *He's obviously sick of me.* / *I know she still cares.* |
| `FUTURE` | 앞으로 일어날 일 예측 | *If I bring it up, she'll leave.* |
| `CAUSE` | 원인·의미에 대한 해석 | *That's why he's been so distant.* |
| `LABEL` | 사람·행동에 붙이는 평가·꼬리표 | *He has serious trust issues.* / *That was so rude.* |
| `GENERAL` | 지나친 일반화(always, never, everyone…) | *Nobody ever listens to me.* |
| `IF` | 반사실·가정·후회(이미 일어난 일을 다르게 돌이켜 봄) | *I should have stayed.* / *It could have gone differently.* |
| `SELF` | 자기 자신에 대한 해석·평가, 자기 상태의 원인 짐작(D-139) | *I'm just bad at people.* / *I think I'm just tired.* |
| `PAST` | 보지 못한 과거 행동·사건에 대한 의심(D-148). `IF`와 다르다: `IF`는 일어난 일을 다르게 가정하는 것이고, `PAST`는 "실제로 있었는지" 자체가 불확실한 것 | *Has he done this before?* / *I bet this isn't the first time.* |

### FEELING — 글쓴이 자신의 감정과 몸의 감각

- *I was so anxious.* / *My chest felt tight.* / *I'm exhausted.*
- ⚠ **"feel like / feel that + 문장"은 감정이 아니라 생각이다.** *I feel like he hates me* → `SPECULATION(MIND)`.
  단, 뒤에 오는 말이 **타인·외부 사건에 대한 주장이 아니라 자기 몸·감정 반응을 관용적으로 과장한 것**이면 예외로 FEELING이다
  (D-148): *I felt like I was about to cry.* / *I felt like I was going crazy.* / *I feel like I'm dying.*
  구분법: "feel like" 뒤를 사실 여부를 물을 수 있는 주장으로 바꿀 수 있으면(그가 정말 날 싫어하는지) SPECULATION, 감정의
  세기를 표현하는 상용구면(울기 직전·죽을 것 같음) FEELING.
- 다른 사람의 감정은 FEELING이 아니다(§4의 규칙 A).
- **FEELING인지 확인하는 법**: 절에 감정 단어(*angry, anxious, sad, awkward, overwhelmed …*)나 몸의 감각(*my chest hurt, I threw up, I was shaking*)이 있는가? 없으면 FEELING이 아니다.
  - 자기에게 붙인 꼬리표(*I have trust issues*) → `SPECULATION(SELF)`
  - 습관적인 자기 행동(*I always say something weird*) → `FACT`(규칙 E)
  - 자기 경험이 있다·없다는 보고(*I've never been through that*) → `FACT`
  - 읽는 사람에게 하는 해명(*Just to be clear, I'm not angry at her*) → `OTHER`

### OTHER — 위 셋 어디에도 속하지 않는 것 (D-137)

- 질문·조언 요청: *What should I do?* / *Am I overreacting?*
- 독자에게 말 걸기·가정해 보라는 말: *Imagine you're in my place.*
- 인사·사과·글에 대한 말: *Sorry for the long post.* / *Throwaway account.*
- 자기 계획·의도: *I'm going to talk to him tomorrow.*

## 3. 판단 순서 (절마다)

```
1. 절 전체가 질문·요청·독자에게 말 걸기·글에 대한 말인가?
     예 → OTHER   (단, 판단이 숨은 수사 의문문은 2번으로: "Why does he always ignore me?")
2. 관찰할 수 없는 것을 주장하거나 짐작하는가?
     예 → SPECULATION (+ target)
3. 글쓴이 자신의 감정·몸의 감각을 말하는가?
     예 → FEELING
4. 나머지(관찰할 수 있는 사건·말·행동·배경) → FACT
```

- 예: *He left without a word, | so he must be furious.* → `FACT` | `SPECULATION(MIND)`
- 예: *I was so angry | when he left.* → `FEELING` | `FACT`
- 절로 나눈 뒤에도 한 절 안에 사실과 추측이 함께 있으면(경계를 못 나눈 경우) 2번 → SPECULATION으로 달고
  `bad_split=1`을 표시한다.
- "사실과 추측이 한 문장에 섞인 비율"은 라벨을 다 단 뒤 문장 단위로 다시 묶어서 계산한다.

## 4. 애매한 경우의 규칙

| 규칙 | 경우 | 판정 | 지어낸 예시 |
|---|---|---|---|
| A | 다른 사람의 감정을 단정 | SPECULATION(MIND) | *She was furious.* |
| A' | 그 사람이 말이나 행동으로 드러낸 것을 서술 | FACT | *She said she was furious.* / *She slammed the door.* |
| B | 전달된 말 | FACT | *He told me he needed space.* |
| C | 셀 수 있는 사실로서의 never/always | FACT | *I have never been to Japan.* |
| C' | 과장된 일반화 | SPECULATION(GENERAL) | *He never thinks about me.* |
| D | 이미 잡힌 일정 | FACT | *We're meeting on Friday.* |
| D' | 자기 계획·의도 | OTHER | *I'm going to tell her.* |
| D'' | 결과 예측 | SPECULATION(FUTURE) | *She'll hate me for it.* |
| E | 습관적인 자기 행동 | FACT | *I cancel almost every interview.* |
| E' | 자기 행동에 대한 평가 | SPECULATION(SELF) | *I overthink everything.* |
| F | 모르겠다는 말 + 도움 요청 | OTHER | *I don't know what to do anymore.* |
| G | 자기 상태에 대한 짐작 | SPECULATION(SELF) | *I think I'm just tired.* |
| H | **주된 주장으로 판단**한다. 명사구 속에 깔린 전제는 보지 않는다 | 주된 주장대로 | *I've never had the typical experiences everyone talks about.* → FACT("everyone talks about"는 전제) |
| I | 동사 없는 조각(앞 절을 보충하는 말) | **앞 절과 같은 레이블** | *I freeze up. \| At work and at home.* → 둘 다 FEELING |
| J | 평가(well, great, awful, rude …)가 절의 주된 주장 | SPECULATION(LABEL) | *So we got along really well.* |
| K | 횟수·기간·수량을 어림한 maybe·about·like | FACT(추측 단서가 있어도 관찰 가능한 사실의 어림) | *We met maybe three times a year.* |
| L | 한 절에 사실과 감정이 함께 있음(경계를 못 나눈 경우) | 판단 순서대로 FEELING + `bad_split=1` | *She called me selfish, which made me furious.* |
| M | 판단이 담기지 않은 수사 의문문(답답함·당황) | OTHER | *What am I even supposed to say to that?* |
| N | 자기 형편·사정에 대한 말(돈, 시간, 건강 상태 등) | FACT | *I can't afford a bigger place.* |
| O | 습관적인 행동과 공황·불안 같은 몸의 반응이 함께 있음 | FEELING(몸의 반응이 핵심) | *When I get there I start panicking and leave.* |
| P | "feel like" 뒤가 자기 몸·감정 반응의 관용적 과장(D-148) | FEELING | *I felt like I was about to cry.* |
| Q | 보지 못한 과거 행동에 대한 의심(D-148) | SPECULATION(PAST) | *Has he done this before?* |

새로운 애매한 경우가 나오면 이 표에 규칙을 추가하고, 버전과 날짜를 맨 아래에 적는다.

## 5. 함께 적는 표시

| 칸 | 값 | 설명 |
|---|---|---|
| `label` | FACT / SPECULATION / FEELING / OTHER | 절 하나에 하나 |
| `target` | MIND / FUTURE / CAUSE / LABEL / GENERAL / IF / SELF / PAST | SPECULATION일 때만 |
| `bad_split` | 0 / 1 | 절 경계가 잘못됐으면 1 |
| `note` | 자유 | 애매했던 이유(원문 복사 금지) |

자해·자살 언급 표시(`flag_selfharm`)는 레이블과 따로, 정제 단계에서 자동으로 붙인다(D-107, D-134).

## 6. 라벨링하지 않는 것(정제 단계에서 빠짐, D-140)

파일럿 메모(§5, §6)를 바탕으로 정했다. 구현은 `src/lib/clean_text.py`, `src/lib/segment.py`.

- 제목(D-141). 본문만 문장으로 나눈다.
- 정제 후 200자 미만인 글
- 단어 3개 미만인 조각(강조용 한 단어 문장 포함). 절로 나눈 뒤 3단어 미만이 된 절은 앞 절에 붙인다.
- 라틴 문자가 아닌 글자는 `[NON_EN]`으로 바뀌고, `[NON_EN]`이 영어 단어보다 많은 문장만 빠진다.
- 이모지, 마크다운·HTML 기호(글자는 남김)
- TL;DR 문단, 첫 문단이 아닌 EDIT/UPDATE 문단
- 마침표 없이 줄을 바꿔 쓴 글은 줄바꿈을 문장 경계로 본다. 이음말이나 쉼표로 끝난 줄은 다음 줄과 잇는다.

## 7. 라벨링 절차

1. **dev 100문장(절 153개, 게시판마다 20문장)**: 본인(A)이 라벨링한다(D-144). 파일럿 글을 포함할 수 있다(D-126).
   하면서 이 가이드를 고친다.
   - 처음 41줄은 A가 직접 달았고, 나머지 112줄에는 **Claude의 제안 라벨**이 채워져 있다. A가 한 줄씩 보고 맞으면 그대로,
     틀리면 고친 뒤 `checked`에 `1`을 적는다. 확인하지 않은 제안 줄은 정답으로 내보내지 않는다.
   - 내보낸 정답에는 출처(`A` / `A_accepted` / `A_edited`)가 남는다. 제안을 그대로 받은 비율은 보고서에 밝힌다
     (제안에 끌려갔을 가능성, D-144).
2. **가이드 고정**: 버전을 올리고 커밋한 뒤 `guide-locked` 태그를 단다.
3. **test 100문장(절 약 160개)**: 본 수집 글에서만 고른다(D-126). **제안 라벨 없이** 본인(A)과 두 번째 라벨러(B)가
   **서로 보지 않고** 따로 단다. B에게는 고정된 이 가이드와 B용 시트만 준다(D-146).
4. 일치도(Cohen's kappa)를 계산한 **뒤에** 의견이 갈린 절을 함께 보고 최종 정답을 정한다.
   그 과정에서 가이드를 바꾸더라도 test 결과는 고정된 버전 기준으로 보고한다.
5. **외부 타당도**: 다른 연구자들이 만든 공개 데이터(Thinking Trap, Pang & Lee)로 분류기를 따로 확인한다(D-145).

## 7-1. 라벨링 시트 쓰는 법

1. 시트 만들기(이미 만들어 둠): `python src/03b_make_label_sheet.py --split dev --annotator A`
   → `data/interim/label_sheet_dev_A.csv`(⛔ 로컬 전용). Excel에서 바로 열린다.
2. 각 줄이 절 하나다. 문장의 첫 절에만 `prev_sentence`(앞 문장)와 `sentence`(문장 전체)가 보이고,
   같은 문장의 다음 절들은 그 아래 줄에 이어진다. 같은 글의 문장끼리 모여 있다.
3. 채울 칸(제안 라벨이 있는 줄은 `suggested_label`·`suggested_target`에 제안이 보존되고, `label`·`target`에도 같은 값이 미리 들어가 있다)
   - `label`: `F`(FACT) / `S`(SPECULATION) / `E`(FEELING, Emotion) / `O`(OTHER). 전체 이름으로 써도 된다.
   - `target`: SPECULATION일 때만 `MIND` / `FUTURE` / `CAUSE` / `LABEL` / `GENERAL` / `IF` / `SELF` / `PAST`
   - `bad_split`: 절 경계가 잘못됐으면 `1`(빈칸은 0으로 본다)
   - `checked`: 제안 라벨이 있는 줄을 확인했으면 `1`(직접 단 줄은 비워도 된다)
   - `note`: 애매했던 이유. **원문을 옮기지 않는다.**
4. `flag_selfharm`이 1인 줄은 자해·자살 언급이 있는 글의 문장이다(D-134). 라벨은 다른 문장과 똑같이 단다.
5. 다 채우면(또는 중간 저장용으로 `--allow-blank`를 붙여): `python src/03c_export_labels.py --split dev --annotator A`
   → 잘못 적은 칸이 있으면 줄 번호를 알려 준다. 문제가 없으면 `annotations/gold_dev_A.csv`(원문 없음)가 생긴다.
6. ⚠ Excel로 저장할 때 형식을 바꾸지 말고 **CSV UTF-8**로 저장한다. 다른 형식으로 저장하면 한글·특수문자가 깨질 수 있다.

## 8. 정한 것과 남은 것

| 번호 | 질문 | 결정 |
|---|---|---|
| 1 | 레이블 수 | 4개(FACT / SPECULATION / FEELING / OTHER) — D-137 |
| 2 | SPECULATION 범위 | 관찰할 수 없는 모든 해석·판단, 독심술은 `target=MIND`로 따로 집계 — D-136 |
| 3 | 사실·추측이 섞인 문장 | 정규식으로 절을 나눠 절마다 라벨 — D-138 |
| 4 | 자기 상태에 대한 짐작 | SPECULATION(SELF) — D-139 |
| 5 | "feel like" + 자기 몸·감정 반응 과장 | FEELING(규칙 P) — D-148 |
| 6 | 보지 못한 과거 행동에 대한 의심 | SPECULATION(PAST, 규칙 Q), target 8번째 추가 — D-148 |
| 남음 | §4 표에 없는 새 애매한 경우 | dev 라벨링을 하며 규칙을 추가한다 |

## 출처

- Therapist Aid, "Fact or Opinion" worksheet. https://therapistaid.com/therapy-worksheet/fact-or-opinion
- Choosing Therapy, "Fact or Opinion Worksheet for Teens." https://www.choosingtherapy.com/therapy-worksheets/fact-or-opinion-worksheet-for-teens/
- Centre for Clinical Interventions(서호주 보건부), "Thought Diary" 사회불안 연습지.
  https://www.cci.health.wa.gov.au/~/media/CCI/Mental-Health-Professionals/Social-Anxiety/Social-Anxiety---Worksheets/Social-Anxiety-Worksheet---10---Thought-Diary-Tri-Fold.pdf
- Psychology Tools, "How To Use CBT Thought Records." https://www.psychologytools.com/self-help/thought-records
- 사고 기록 7칸 구성: Greenberger & Padesky, *Mind Over Mood*(원문 미열람, D-110)

---

| 버전 | 날짜 | 바뀐 점 |
|---|---|---|
| v0.1 | 2026-11-29 | 첫 초안(파일럿 읽기 메모와 샘플 657문장을 바탕으로) |
| v0.2 | 2026-11-29 | 핵심 선택 4가지 확정. 라벨링 단위를 절로 바꾸고 `mixed` 대신 `bad_split` 표시 |
| v0.3 | 2026-11-29 | 라벨링 시트 쓰는 법(§7-1), 정제 기준 반영(§6), dev 세트 구성(200문장 → 절 299개) |
| v0.4 | 2026-11-29 | dev 첫 41줄 검토 반영(D-143): FEELING 확인법, `bad_split` 뜻, 규칙 H~O 추가 |
| v0.5 | 2026-11-29 | dev 100문장으로 줄임, 제안 라벨과 `checked` 확인 절차, 외부 데이터 검증(D-144, D-145). 같은 날 두 번째 라벨러를 다시 두기로 함(D-146) |
| v0.6 | 2026-11-29 | 제안 라벨 검토 중 나온 새 경우 2개 확정(D-148): 규칙 P("feel like" + 몸·감정 반응 과장 → FEELING), 규칙 Q(보지 못한 과거 행동 의심) + target `PAST` 추가(8개) |
