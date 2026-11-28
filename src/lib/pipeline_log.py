"""단계별 행 수를 outputs/logs/pipeline_counts.csv에 한 줄씩 추가하는 도우미.

모든 단계 스크립트(01_check, 02_collect, 03_clean ...)는 작업이 끝날 때
log_counts()를 한 번 호출해서 "몇 개가 들어와서 몇 개가 나갔는지"를 남긴다.

행 수를 적는 규칙:
- 수집 단계: input_rows = 요청한 개수, output_rows = 실제로 받은 개수
- 거르는 단계: input_rows = 들어온 수, output_rows = 남은 수
- 문장 분리처럼 행이 늘어나는 단계: expands=True 로 표시(dropped는 빈칸)

사용 예:
    from lib.pipeline_log import log_counts
    log_counts(run_id="pilot-20261125", stage="2_drop_dup", script="03_clean.py",
               input_rows=200, output_rows=187, drop_reason="dup 13",
               params="min_chars=200")
    log_counts(run_id="pilot-20261125", stage="3_split_sentences", script="03_clean.py",
               input_rows=187, output_rows=1520, expands=True)
"""
import csv
import subprocess
from datetime import datetime
from pathlib import Path

# 프로젝트 최상위 폴더(src/lib/의 두 단계 위)
ROOT = Path(__file__).resolve().parents[2]
LOG_PATH = ROOT / "outputs" / "logs" / "pipeline_counts.csv"
FIELDS = [
    "run_id",       # 실행 묶음 이름. 예: pilot-20261125, main-20261202
    "timestamp",    # 기록 시각(ISO 8601, 시간대 포함. 예: 2026-11-25T03:50:17+09:00)
    "stage",        # 단계 이름. 번호_동사_대상 형식. 예: 1_collect_posts, 2_drop_dup
    "script",       # 실행한 파일 이름
    "input_rows",   # 들어온 행 수
    "output_rows",  # 나간 행 수
    "dropped",      # input_rows - output_rows (자동 계산, 행이 늘어나는 단계는 빈칸)
    "drop_reason",  # 빠진 이유와 개수. 여러 개면 ; 로 구분
    "params",       # 이 실행에 쓴 주요 설정값
    "git_commit",   # 실행 당시 코드 버전(git 짧은 해시, 없으면 빈칸)
]


def _git_commit():
    """현재 git 커밋의 짧은 해시를 돌려준다. git이 없거나 커밋 전이면 빈 문자열."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT, capture_output=True, text=True, timeout=5,
        )
        return result.stdout.strip()
    except Exception:
        return ""


def log_counts(run_id, stage, script, input_rows, output_rows,
               drop_reason="", params="", expands=False):
    """한 단계의 입력·출력 행 수를 로그 파일 끝에 추가한다."""
    if expands:
        dropped = ""
    else:
        dropped = input_rows - output_rows
        if dropped < 0:
            # 거르는 단계에서 행이 늘었다면 코드 실수일 가능성이 크다.
            print(f"[경고] {stage}: 출력({output_rows})이 입력({input_rows})보다 많습니다. "
                  "행이 늘어나는 단계라면 expands=True 로 호출하세요.")

    is_new = not LOG_PATH.exists()
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow({
            "run_id": run_id,
            "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
            "stage": stage,
            "script": script,
            "input_rows": input_rows,
            "output_rows": output_rows,
            "dropped": dropped,
            "drop_reason": drop_reason,
            "params": params,
            "git_commit": _git_commit(),
        })
