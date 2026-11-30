"""전체 파이프라인을 한 번에 돌린다(제출용 재현 확인, A10).

이미 모은 데이터(raw 또는 --source snapshot)로 03(정제)~06(평가), 07(발표용 그림)까지 돌린다.
02_collect.py(API 수집)는 시간이 걸리고 같은 run_id로 다시 실행하면 거부되므로(raw 덮어쓰기 방지, D-003)
기본에서 뺐다. 새로 수집하려면 `python src/02_collect.py ...`를 먼저 따로 실행한다(README 참고).

실행 예:
    python run_all.py
    python run_all.py --source snapshot
    python run_all.py --run-ids pilot-20261125 main-20261129 --skip-ablation --skip-thinking-trap
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"


def run(args):
    print(f"$ python {' '.join(args)}")
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def main():
    ap = argparse.ArgumentParser(description="03_clean~06_evaluate를 순서대로 실행(제출용 재현 확인)")
    ap.add_argument("--run-ids", nargs="+", default=["pilot-20261125", "main-20261129"])
    ap.add_argument("--source", choices=["raw", "snapshot"], default="raw")
    ap.add_argument("--skip-ablation", action="store_true", help="dev 절제 실험은 건너뛴다(시간이 더 걸림)")
    ap.add_argument("--skip-thinking-trap", action="store_true", help="외부 데이터 검증은 건너뛴다(인터넷 필요)")
    args = ap.parse_args()

    run([str(SRC / "03_clean.py"), "--run-ids", *args.run_ids, "--source", args.source])
    run([str(SRC / "04_extract.py")])
    run([str(SRC / "05_classify.py")])
    run([str(SRC / "06_evaluate.py")])
    if not args.skip_ablation:
        run([str(SRC / "06_evaluate.py"), "--ablation"])
    if not args.skip_thinking_trap:
        run([str(SRC / "06_evaluate.py"), "--thinking-trap"])
    run([str(SRC / "07_figures.py")])  # 발표용 그림 3장(outputs/logs/ CSV만 읽음, D-152)

    print("\n끝. outputs/logs/test_metrics.csv, outputs/figures/, outputs/logs/dev_ablation.csv, "
          "outputs/logs/thinking_trap_validation.csv, outputs/figures/fig_slide*.png를 확인한다.")


if __name__ == "__main__":
    main()
