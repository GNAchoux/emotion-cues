"""Arctic Shift API 호출 도우미.

- 기본 주소: https://arctic-shift.photon-reddit.com/api
- 요청이 너무 많으면 429 응답이 오고, X-RateLimit-Reset 헤더(초)만큼 기다린 뒤 다시 시도한다.
- 422·5xx·"Query timed out"이 오면 잠시 쉬었다가 다시 시도한다(422는 일시적인 경우가 있음, 2026-11-25 확인).
- 파라미터 이름(subreddit, after, before, limit, sort, fields)과 응답 형태({"data": [...]})는
  공개 문서와 예시를 바탕으로 작성했다. 2단계 첫 실행에서 실제 응답으로 확인한다.
"""
import time

import requests

BASE_URL = "https://arctic-shift.photon-reddit.com/api"
HEADERS = {"User-Agent": "epp-emotion-cues/0.1 (university class project)"}
REQUEST_GAP_SEC = 1.0  # 요청 사이 기본 간격. 서버에 부담을 주지 않기 위함


def search_posts(subreddit, after, before, limit=100, sort="asc",
                 fields=None, extra=None, max_retries=5):
    """게시판 하나에서 기간(after 이상, before 미만)의 게시글을 가져온다.

    반환값: (게시글 dict 리스트, 실제 요청 URL)
    after/before 는 'YYYY-MM-DD' 문자열.
    extra: 추가 조건 dict. 예) {"over_18": "false"} → NSFW 글 제외(2026-11-25 동작 확인)
    """
    params = {
        "subreddit": subreddit,
        "after": after,
        "before": before,
        "limit": limit,
        "sort": sort,
    }
    if fields:
        params["fields"] = ",".join(fields)
    if extra:
        params.update(extra)

    last_error = ""
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(f"{BASE_URL}/posts/search", params=params,
                                headers=HEADERS, timeout=60)
        except requests.RequestException as e:
            last_error = f"연결 오류: {e}"
            print(f"  [재시도 {attempt}/{max_retries}] {last_error}")
            time.sleep(5 * attempt)
            continue

        if resp.status_code == 429:
            wait = float(resp.headers.get("X-RateLimit-Reset", 10)) + 1
            print(f"  [대기] 요청 제한(429). {wait:.0f}초 후 다시 시도")
            time.sleep(wait)
            continue

        # 422·5xx·timeout은 같은 요청이 잠시 뒤에 성공하는 경우가 있어 다시 시도한다.
        # (2026-11-25: 422가 난 요청을 바로 다시 보냈을 때 정상 응답을 확인함)
        if (resp.status_code == 422 or resp.status_code >= 500
                or "timed out" in resp.text[:300].lower()):
            last_error = f"서버 응답 {resp.status_code}: {resp.text[:300]}"
            print(f"  [재시도 {attempt}/{max_retries}] {last_error}")
            time.sleep(5 * attempt)
            continue

        if not resp.ok:
            raise RuntimeError(f"{subreddit}: 서버 응답 {resp.status_code}: {resp.text[:300]}\n요청: {resp.url}")

        body = resp.json()
        posts = body.get("data", []) if isinstance(body, dict) else body
        time.sleep(REQUEST_GAP_SEC)
        return posts, resp.url

    raise RuntimeError(f"{subreddit}: {max_retries}번 시도했지만 실패했습니다. 마지막 오류: {last_error}")
