"""발표자료용 그림 3장을 outputs/logs/의 CSV만 읽어서 그린다(7-2 시각화 V4·V6·V8, D-152).

숫자는 코드에 적지 않고 전부 CSV에서 읽는다(손편집 없이 재현, D-128). 정답 파일(annotations/)이나
원문(data/)은 열지 않는다. test 혼동 행렬은 06_evaluate.py가 이미 만든 그림을 그대로 쓴다.

입력:
    outputs/logs/dev_metrics.csv              마지막 iteration의 classifier·baseline 행
    outputs/logs/test_metrics.csv             마지막 timestamp의 classifier·baseline 행
    outputs/logs/thinking_trap_validation.csv 마지막 행
    outputs/logs/dev_ablation.csv             delta_accuracy가 0이 아닌 규칙 묶음
출력(같은 이름으로 덮어씀):
    outputs/figures/fig_slide7_dev_vs_test.png   연습·처음 보는 데이터의 정확도·추측 판정 점수
    outputs/figures/fig_slide8_mind_recall.png   독심술을 잡아낸 비율 + 목표 50% 선
    outputs/figures/fig_slide10_ablation.png     규칙 묶음을 하나씩 뺐을 때 정확도 변화

실행:
    python src/07_figures.py
"""
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 창을 띄우지 않고 파일로만 저장
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.pipeline_log import log_counts

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "outputs" / "logs"
FIGS = ROOT / "outputs" / "figures"

# ── 스타일 ──
BG = "#faf9f8"
C_OURS = "#564333"      # 우리 규칙
C_BASE = "#daccb8"      # 기준선
C_TARGET = "#a2684b"    # 목표선
C_TEXT = "#2b2420"
FIGSIZE = (12, 6.75)    # 16:9
DPI = 200

# 한글 글꼴: Windows → macOS → 나눔 순서. 마지막 둘은 리눅스에서 확인용으로 쓰는 대체 글꼴.
FONT_CANDIDATES = ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans CJK JP"]

# 규칙 묶음(06_evaluate.py의 ABLATION_GROUPS) → 화면에 쓸 한국어 이름
GROUP_NAMES_KO = {
    "FEELING_WORD": "감정 표현",
    "SPEC_MIND": "남의 마음 짐작",
    "SPEC_SELF": "자기 평가",
    "SPEC_CAUSE": "원인 짐작",
    "SPEC_LABEL": "딱지 붙이기",
    "SPEC_GENERAL": "일반화",
    "SPEC_FUTURE": "앞일 짐작",
    "FEELING_IDIOM": "감정 관용구",
}


def setup_style():
    """설치된 한글 글꼴을 고른다. 없으면 경고만 내고 계속한다(다른 PC에서 멈추지 않게)."""
    installed = {f.name for f in font_manager.fontManager.ttflist}
    chosen = next((name for name in FONT_CANDIDATES if name in installed), None)
    if chosen:
        plt.rcParams["font.family"] = chosen
    else:
        warnings.warn(f"한글 글꼴({', '.join(FONT_CANDIDATES[:3])})을 찾지 못했습니다. "
                      "그림의 한글이 네모로 보일 수 있습니다.")
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.facecolor"] = BG
    plt.rcParams["axes.facecolor"] = BG
    plt.rcParams["savefig.facecolor"] = BG
    plt.rcParams["text.color"] = C_TEXT
    plt.rcParams["axes.labelcolor"] = C_TEXT
    plt.rcParams["xtick.color"] = C_TEXT
    plt.rcParams["ytick.color"] = C_TEXT
    return chosen


def read_csv(name):
    path = LOGS / name
    if not path.exists():
        sys.exit(f"[오류] {path} 가 없습니다. 먼저 05_classify.py --eval-dev / 06_evaluate.py를 실행하세요.")
    return pd.read_csv(path, dtype={"iteration": str, "timestamp": str})


def pick_models(df, time_col, label):
    """마지막 시각의 classifier·baseline 행을 하나씩 돌려준다."""
    last = df[time_col].max()
    rows = df[df[time_col] == last].set_index("model")
    for m in ("classifier", "baseline"):
        if m not in rows.index:
            sys.exit(f"[오류] {label}의 {time_col}={last}에 {m} 행이 없습니다.")
    n_times = df[time_col].nunique()
    print(f"  {label}: {time_col}={last} 사용 (기록 {n_times}회 중 마지막)")
    return rows.loc["classifier"], rows.loc["baseline"], last


def clean_axes(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color("#bdb3a7")
    ax.spines["bottom"].set_color("#bdb3a7")
    ax.tick_params(length=0)


def fig_slide7(dev_c, dev_b, test_c, test_b):
    groups = ["연습 데이터", "처음 보는 데이터"]
    panels = [("정확도", "accuracy"), ("추측 판정 점수", "speculation_f1")]
    fig, axes = plt.subplots(1, 2, figsize=FIGSIZE, dpi=DPI)
    width = 0.36
    checks = []
    for ax, (title, col) in zip(axes, panels):
        ours = [float(dev_c[col]), float(test_c[col])]
        base = [float(dev_b[col]), float(test_b[col])]
        xs = range(len(groups))
        b1 = ax.bar([x - width / 2 for x in xs], ours, width, color=C_OURS, label="우리 규칙")
        b2 = ax.bar([x + width / 2 for x in xs], base, width, color=C_BASE, label="기준선")
        for bars in (b1, b2):
            for bar in bars:
                v = bar.get_height()
                ax.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.2f}",
                        ha="center", va="bottom", fontsize=16, fontweight="bold")
        ax.set_xticks(list(xs))
        ax.set_xticklabels(groups, fontsize=15)
        ax.set_ylim(0, 1)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.tick_params(axis="y", labelsize=12)
        ax.set_title(title, fontsize=20, fontweight="bold", pad=14)
        clean_axes(ax)
        for g, o, b in zip(groups, ours, base):
            checks.append(("slide7", f"{title}/{g}", f"우리 규칙 {o:.4f}", f"기준선 {b:.4f}"))
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, fontsize=15,
               bbox_to_anchor=(0.5, 0.995))
    fig.tight_layout(rect=(0, 0, 1, 0.93), w_pad=4)
    out = FIGS / "fig_slide7_dev_vs_test.png"
    fig.savefig(out)
    plt.close(fig)
    return out, checks


def fig_slide8(dev_c, test_c, tt):
    labels = ["연습 데이터", "처음 보는 데이터", f"외부 공개 데이터\n({int(tt['n_mindreading'])}문장)"]
    values = [float(dev_c["mind_recall"]) * 100, float(test_c["mind_recall"]) * 100,
              float(tt["mind_recall"]) * 100]
    target = 50  # eval_plan.md §4 목표치(MIND 재현율 ≥0.50)
    fig, ax = plt.subplots(figsize=FIGSIZE, dpi=DPI)
    bars = ax.bar(range(3), values, 0.55, color=C_OURS)
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 1.5, f"{v:.1f}%",
                ha="center", va="bottom", fontsize=18, fontweight="bold")
    ax.axhline(target, color=C_TARGET, linestyle="--", linewidth=2.2)
    ax.text(2.42, target + 1.5, f"목표 {target}%", color=C_TARGET, ha="right", va="bottom",
            fontsize=15, fontweight="bold")
    ax.set_xticks(range(3))
    ax.set_xticklabels(labels, fontsize=15)
    ax.set_ylim(0, 100)
    ax.set_yticks(range(0, 101, 25))
    ax.set_yticklabels([f"{t}%" for t in range(0, 101, 25)], fontsize=12)
    ax.set_ylabel("독심술을 잡아낸 비율", fontsize=15)
    clean_axes(ax)
    fig.tight_layout()
    out = FIGS / "fig_slide8_mind_recall.png"
    fig.savefig(out)
    plt.close(fig)
    checks = [("slide8", l.replace("\n", " "), f"{v:.1f}%", "") for l, v in zip(labels, values)]
    return out, checks


def fig_slide10(abl):
    df = abl[abl["delta_accuracy"] != 0].copy()
    unknown = [g for g in df["group"] if g not in GROUP_NAMES_KO]
    if unknown:
        warnings.warn(f"한국어 이름이 없는 규칙 묶음: {unknown} — 원래 이름으로 표시합니다.")
    df["name_ko"] = df["group"].map(lambda g: GROUP_NAMES_KO.get(g, g))
    df["delta_pp"] = df["delta_accuracy"] * 100
    df = df.sort_values("delta_pp", kind="stable")  # 많이 떨어지는 묶음이 먼저
    fig, ax = plt.subplots(figsize=FIGSIZE, dpi=DPI)
    ys = range(len(df))
    ax.barh(list(ys), df["delta_pp"], 0.6, color=C_OURS)
    for y, v in zip(ys, df["delta_pp"]):
        ax.text(v - 0.12, y, f"{v:.1f}%p", ha="right", va="center", fontsize=14, fontweight="bold")
    ax.set_yticks(list(ys))
    ax.set_yticklabels(df["name_ko"], fontsize=15)
    ax.invert_yaxis()  # 첫 행(가장 많이 떨어짐)을 맨 위로
    lo = df["delta_pp"].min()
    ax.set_xlim(lo * 1.3, 0)
    ax.axvline(0, color="#8a7e72", linewidth=1)
    ax.set_xlabel("빼기 전과 비교한 정확도 변화 (%p)", fontsize=14)
    ax.tick_params(axis="x", labelsize=12)
    ax.set_title("규칙 묶음을 하나씩 빼면 (연습 데이터 정확도 변화)", fontsize=20, fontweight="bold", pad=16)
    clean_axes(ax)
    ax.spines["left"].set_visible(False)
    fig.tight_layout()
    out = FIGS / "fig_slide10_ablation.png"
    fig.savefig(out)
    plt.close(fig)
    checks = [("slide10", f"{n} ({g})", f"{v:.1f}%p", f"원값 {d}")
              for n, g, v, d in zip(df["name_ko"], df["group"], df["delta_pp"], df["delta_accuracy"])]
    return out, checks, len(df)


def main():
    font = setup_style()
    print(f"한글 글꼴: {font or '(없음)'}")
    FIGS.mkdir(parents=True, exist_ok=True)

    dev = read_csv("dev_metrics.csv")
    test = read_csv("test_metrics.csv")
    tt_all = read_csv("thinking_trap_validation.csv")
    abl = read_csv("dev_ablation.csv")
    tt = tt_all.iloc[-1]

    dev_c, dev_b, dev_ts = pick_models(dev, "iteration", "dev_metrics.csv")
    test_c, test_b, test_ts = pick_models(test, "timestamp", "test_metrics.csv")

    out7, c7 = fig_slide7(dev_c, dev_b, test_c, test_b)
    out8, c8 = fig_slide8(dev_c, test_c, tt)
    out10, c10, n_groups = fig_slide10(abl)

    # 그림에 들어간 값을 그대로 출력해서 CSV와 바로 대조할 수 있게 한다.
    print("\n그림에 넣은 값:")
    for slide, item, a, b in c7 + c8 + c10:
        print(f"  [{slide}] {item}: {a} {b}".rstrip())
    print("\n저장:")
    for p in (out7, out8, out10):
        print(f"  {p.relative_to(ROOT)}")

    n_rows_read = len(dev) + len(test) + len(tt_all) + len(abl)
    log_counts(run_id="n/a", stage="7_make_figures", script="07_figures.py",
               input_rows=n_rows_read, output_rows=3, expands=True,
               drop_reason="", params=f"dev={dev_ts};test={test_ts};ablation_groups={n_groups};font={font or 'none'}")


if __name__ == "__main__":
    main()
