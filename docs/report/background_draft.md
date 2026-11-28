# 실험 배경 초안 (D-118)

## 왜 사실과 추측을 나누는가

인지행동치료(CBT)의 사고 기록(thought record)은 상황, 자동적 사고, 그 생각을 지지하는 근거와 반대하는 근거를
차례로 적게 해서, 일어난 일(사실)과 그에 대한 해석(추측)을 분리해 보도록 돕는다(NHS; Psychology Tools,
원출처 Beck 1976·Padesky 1983은 2차 출처로 확인). 이 프로젝트는 그중 "사실과 추측을 나누는" 단계를
정규표현식으로 흉내 낼 수 있는지 확인한다.

## 왜 독심술(mind reading)에 초점을 두는가

독심술은 근거 없이 다른 사람의 생각을 안다고 단정하는 인지 왜곡으로, 점치기(fortune telling)와 함께 "성급한 결론(jumping to conclusions)"의 하위 범주로 분류된다(인지 왜곡 NLP 서베이, arXiv:2508.09878).
독심술이 가장 흔한 인지 왜곡은 아니다. 실제 사례 600건을 모은 Thinking Trap 데이터셋에서 독심술은 71건으로, 과잉일반화(107건)나 꼬리표 붙이기(102건)보다 적다(Sharma 외, 2023). 그런데도 이 프로젝트가 독심술에
초점을 두는 이유는 네 가지다.

1. **사실과 추측의 거리가 가장 큰 영역이다.** 타인의 마음은 직접 관찰할 수 없다. Ickes의 공감 정확도
   연구에서 낯선 사람끼리는 상대의 생각을 평균 약 20%, 친구 사이도 30~40% 정도만 맞혔다. 사실(상대가 한
   말과 행동)과 추측(상대의 속마음)이 가장 쉽게 뒤섞이는 곳이 인간관계다.
2. **추측을 확인하는 방법이 분명하다.** Eyal, Steffel & Epley(2018)의 25개 실험에서 "상대 입장이 되어
   보기"는 정확도를 높이지 못했고, 정확도를 높인 것은 상대에게 직접 묻는 것이었다. 사실과 추측을 나누면
   "무엇을 확인해야 하는지"가 드러난다는 점에서, 이 분리는 실제 행동으로 이어질 수 있다.
3. **정규표현식으로 다루기 좋은 언어 형태를 가진다.** 독심술 문장은 "타인 주어 + 마음 상태를 나타내는 동사·
   형용사 + 추측이나 확신의 표지"(예: _she probably thinks…_, _he must be mad at me_)처럼 비교적 일정한
   형태로 나타난다(초안 단계의 판단, 파일럿 데이터로 확인 필요). 반면 과잉일반화의 핵심은 _always_,
   _never_ 같은 범위 표현이라, 사실/추측과는 다른 축의 문제다.
4. **걱정과 반추의 주제와 맞닿아 있다.** 범불안장애 집단과 대조군 모두에서 가장 흔한 걱정 주제는
   가족·대인관계였다(Roemer, Molina & Borkovec, 1997). 사회불안 모델에서도 타인의 반응을 지나치게
   부정적으로 해석하는 것이 핵심 요소다(Clark & Wells, 1995).

## 한계로 밝혀 둘 점

- 독심술은 여러 인지 왜곡 중 하나일 뿐이며, 이 프로젝트의 결과를 인지 왜곡 전체로 일반화하지 않는다.
- 분류 대상은 문장의 서술 형식이며, 문장 내용이 실제로 참인지는 판단하지 않는다(D-119 제안).
- 이 도구는 치료나 진단을 대신하지 않는다.

## 참고 문헌

- Clark, D. M., & Wells, A. (1995). A cognitive model of social phobia. In R. G. Heimberg et al. (Eds.), _Social Phobia: Diagnosis, Assessment, and Treatment_ (pp. 69–93). Guilford Press.
- Eyal, T., Steffel, M., & Epley, N. (2018). Perspective mistaking: Accurately understanding the mind of another requires getting perspective, not taking perspective. _Journal of Personality and Social Psychology, 114_(4), 547–571. https://doi.org/10.1037/pspa0000115
- Ickes, W. (2003). _Everyday Mind Reading_. Prometheus Books.
- Chicago Booth Review, SAGE Encyclopedia of Human Relationships
- Roemer, L., Molina, S., & Borkovec, T. D. (1997). An investigation of worry content among generally anxious individuals. _Journal of Nervous and Mental Disease, 185_(5), 314–319. (원문 대조 필요)
- Sharma, A. et al. (2023). Cognitive Reframing of Negative Thoughts through Human-Language Model Interaction. _ACL 2023_. https://arxiv.org/abs/2305.02466 (항목별 건수는 arXiv:2503.15979의 집계 기준)
- A Survey of Cognitive Distortion Detection and Classification in NLP. arXiv:2508.09878.
