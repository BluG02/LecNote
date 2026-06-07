import json
import re
import httpx

from app.config import settings


def _chat(prompt: str) -> str:
    """HyperCLOVA X(CLOVA Studio) Chat Completions 호출. 응답 텍스트 반환."""
    headers = {
        "Authorization": f"Bearer {settings.clova_studio_api_key}",
        "X-NCP-CLOVASTUDIO-REQUEST-ID": settings.clova_studio_request_id,
        "Content-Type": "application/json",
    }
    body = {"messages": [{"role": "user", "content": prompt}],
            "maxTokens": 1024, "temperature": 0.3}
    res = httpx.post(
        "https://clovastudio.stream.ntruss.com/testapp/v1/chat-completions/HCX-003",
        headers=headers, json=body, timeout=60,
    )
    res.raise_for_status()
    return res.json()["result"]["message"]["content"]


_OUT_LANG = {
    "ko": {"sum": "한국어로", "q": "한국어로"},
    "en": {"sum": "in English", "q": "in English"},
}

_MAX_INPUT = 4000


def summarize(text: str, output_lang: str = "ko") -> str:
    lang = _OUT_LANG.get(output_lang, _OUT_LANG["ko"])
    prompt = (
        f"다음 강의 구간 내용을 학습 노트용으로 핵심만 간결히 {lang['sum']} 요약해줘.\n\n"
        f"{text[:_MAX_INPUT]}"
    )
    return _chat(prompt)


def _parse_questions(data: list) -> list[dict]:
    results = []
    for q in data:
        try:
            results.append({
                "question": q["question"],
                "options": q.get("options"),
                "answer": q["answer"],
            })
        except (KeyError, TypeError):
            continue
    return results


def generate_questions(text: str, count: int = 3, output_lang: str = "ko") -> list[dict]:
    if not text.strip():
        return []
    lang = _OUT_LANG.get(output_lang, _OUT_LANG["ko"])
    prompt = (
        f"다음 강의 내용으로 연습문제 {count}개를 {lang['q']} 만들어줘. "
        "반드시 JSON 배열 형식으로만 출력하고 다른 설명은 절대 쓰지 마. "
        "각 항목은 question, options(객관식이면 보기 문자열 배열, 단답형이면 null), "
        "answer 필드를 포함해야 해.\n\n"
        f"{text[:_MAX_INPUT]}"
    )
    raw = _chat(prompt)

    # 마크다운 코드펜스 제거 후 직접 파싱 시도
    cleaned = re.sub(r"```(?:json)?\s*|\s*```", "", raw).strip()
    try:
        data = json.loads(cleaned)
        if isinstance(data, list):
            return _parse_questions(data)
    except (json.JSONDecodeError, ValueError):
        pass

    # 정규식으로 JSON 배열 추출 폴백
    match = re.search(r"\[.*\]", raw, re.DOTALL)
    if not match:
        return []
    try:
        data = json.loads(match.group(0))
        return _parse_questions(data)
    except (json.JSONDecodeError, ValueError):
        return []
