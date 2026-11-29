"""평가 지표 계산(`docs/eval_plan.md` §2). dev 반복 평가(05_classify.py --eval-dev)와
test 1회 평가(06_evaluate.py)가 같은 함수를 써서 지표 계산 방식을 하나로 맞춘다.

matplotlib는 그림을 그릴 때(plot_confusion)만 불러온다. 숫자 지표만 쓰는 코드는 matplotlib 없이도 돈다.
"""


def accuracy(y_true, y_pred):
    n = len(y_true)
    return sum(t == p for t, p in zip(y_true, y_pred)) / n if n else 0.0


def confusion_matrix(y_true, y_pred, labels):
    """{정답: {예측: 개수}} 형태."""
    cm = {t: {p: 0 for p in labels} for t in labels}
    for t, p in zip(y_true, y_pred):
        cm[t][p] += 1
    return cm


def precision_recall_f1(y_true, y_pred, labels):
    """레이블별 {precision, recall, f1, n}과 macro 평균을 돌려준다."""
    per_label = {}
    for lab in labels:
        tp = sum(t == lab and p == lab for t, p in zip(y_true, y_pred))
        fp = sum(t != lab and p == lab for t, p in zip(y_true, y_pred))
        fn = sum(t == lab and p != lab for t, p in zip(y_true, y_pred))
        n = sum(t == lab for t in y_true)
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        per_label[lab] = {"precision": precision, "recall": recall, "f1": f1, "n": n}
    macro_f1 = sum(v["f1"] for v in per_label.values()) / len(labels) if labels else 0.0
    return per_label, macro_f1


def plot_confusion(cm, labels, path, title):
    """혼동 행렬을 그림 파일로 저장한다(흰/검만 쓰는 흑백 세로줄 음영, 색각 이상에도 구분됨)."""
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "Malgun Gothic"  # Windows 한글 글꼴(없으면 네모로 깨짐)
    plt.rcParams["axes.unicode_minus"] = False
    data = [[cm[t][p] for p in labels] for t in labels]
    fig, ax = plt.subplots(figsize=(1.6 * len(labels) + 1, 1.6 * len(labels) + 1))
    im = ax.imshow(data, cmap="Greys")
    ax.set_xticks(range(len(labels)), labels, rotation=30, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("예측")
    ax.set_ylabel("정답")
    ax.set_title(title)
    vmax = max((max(row) for row in data), default=1) or 1
    for i, row in enumerate(data):
        for j, v in enumerate(row):
            ax.text(j, i, str(v), ha="center", va="center",
                    color="white" if v > vmax / 2 else "black")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    # 지어낸 예시로 동작 확인: python src/lib/metrics.py
    y_true = ["FACT", "FACT", "SPECULATION", "SPECULATION", "FEELING"]
    y_pred = ["FACT", "SPECULATION", "SPECULATION", "SPECULATION", "FEELING"]
    labels = ["FACT", "SPECULATION", "FEELING", "OTHER"]
    assert accuracy(y_true, y_pred) == 4 / 5
    per_label, macro = precision_recall_f1(y_true, y_pred, labels)
    assert per_label["SPECULATION"]["recall"] == 1.0
    assert round(per_label["FACT"]["precision"], 2) == 1.0
    print("모두 통과")
