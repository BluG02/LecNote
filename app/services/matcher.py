import re

_STOPWORDS = {
    # Korean particles / conjunctions
    "이", "가", "은", "는", "을", "를", "의", "에", "와", "과", "도", "만",
    "에서", "로", "으로", "에게", "한테", "부터", "까지", "보다", "처럼",
    "이다", "있다", "없다", "하다", "되다", "것", "수", "때", "그", "이것",
    "저", "나", "우리", "그리고", "그래서", "하지만", "또한", "즉", "더",
    "또", "및", "등", "이런", "저런", "어떤", "어떻게", "왜", "언제",
    # English function words
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "of", "in", "to", "for",
    "on", "at", "by", "from", "with", "and", "or", "but", "not", "this",
    "that", "it", "we", "you", "they", "he", "she", "i", "so", "also",
    "just", "then", "as", "if", "its", "their", "our", "what", "which",
}

_MIN_SCORE = 2  # 최소 토큰 겹침 수 — 미달 시 '기타 설명'으로 분류


def _tokens(text: str) -> set[str]:
    raw = set(re.findall(r"[0-9a-zA-Z가-힣]+", text.lower()))
    return raw - _STOPWORDS


def _score(seg_text: str, slide_text: str) -> int:
    return len(_tokens(seg_text) & _tokens(slide_text))


def match_slides_to_segments(slides: list[dict], segments: list[dict]) -> list[dict]:
    """DP 기반 단조 최적 매칭.

    greedy 방식의 조기 lock-in 문제를 해결하기 위해 전역 점수 최대화 DP를 사용.
    O(n*m) 시간복잡도 (prefix-max 최적화 적용).
    """
    if not slides or not segments:
        return []

    n = len(segments)
    m = len(slides)

    # score[i][j]: segment i ↔ slide j 토큰 유사도
    score = [
        [_score(segments[i]["text"], slides[j]["text"]) for j in range(m)]
        for i in range(n)
    ]

    NEG_INF = float("-inf")
    # dp[i][j]: segment i를 slide j에 배정했을 때의 최대 누적 점수
    dp = [[NEG_INF] * m for _ in range(n)]
    # prev[i][j]: 역추적용 — segment i를 slide j에 배정할 때 segment i-1의 최적 slide 인덱스
    prev = [[-1] * m for _ in range(n)]

    for j in range(m):
        dp[0][j] = score[0][j]

    for i in range(1, n):
        # prefix max: k <= j 범위에서 dp[i-1][k]의 최대값과 위치를 O(m)으로 계산
        running_max = NEG_INF
        running_k = -1
        prefix_max = [NEG_INF] * m
        prefix_k = [-1] * m
        for k in range(m):
            if dp[i - 1][k] > running_max:
                running_max = dp[i - 1][k]
                running_k = k
            prefix_max[k] = running_max
            prefix_k[k] = running_k

        for j in range(m):
            best_prev = prefix_max[j]
            dp[i][j] = score[i][j] + (best_prev if best_prev != NEG_INF else 0)
            prev[i][j] = prefix_k[j]

    # 마지막 세그먼트의 최적 슬라이드 탐색 후 역추적
    best_final = max(range(m), key=lambda j: dp[n - 1][j])
    assignment = [-1] * n
    j = best_final
    for i in range(n - 1, -1, -1):
        assignment[i] = j
        if i > 0:
            j = prev[i][j]

    # 최소 임계값 미달 세그먼트 → '기타 설명' 버킷(-1)
    buckets: dict[int, list[str]] = {}
    for i, seg in enumerate(segments):
        slide_j = assignment[i]
        if score[i][slide_j] < _MIN_SCORE:
            target = -1
        else:
            target = slides[slide_j]["index"]
        buckets.setdefault(target, []).append(seg["text"])

    title_by_index = {s["index"]: s["title"] for s in slides}
    text_by_index = {s["index"]: s["text"] for s in slides}
    sections = []
    for idx in sorted(buckets.keys(), key=lambda x: (x == -1, x)):
        sections.append({
            "section_index": idx,
            "section_title": "기타 설명" if idx == -1 else title_by_index.get(idx, ""),
            "slide_text": "" if idx == -1 else text_by_index.get(idx, ""),
            "transcript": " ".join(buckets[idx]),
        })
    return sections
