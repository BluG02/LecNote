import httpx

from app.config import settings


class STTError(Exception):
    pass


def normalize_segments(raw: dict) -> list[dict]:
    out = []
    for s in raw.get("segments", []):
        out.append({
            "start_ms": s["start"],
            "end_ms": s["end"],
            "text": s["text"].strip(),
        })
    return out


_LANG_MAP = {"ko": "ko-KR", "en": "en-US"}


def transcribe(audio_url: str, lang: str = "ko", **kwargs) -> list[dict]:
    """Object Storage URL을 CLOVA Speech sync 모드로 STT 변환.

    lang: 입력 음성 언어("ko"/"en"). 출력 언어와 무관.
    sync 모드: 결과를 응답 본문에 직접 반환 — resultToObs 불필요.
    """
    headers = {
        "X-CLOVASPEECH-API-KEY": settings.clova_speech_secret,
        "Content-Type": "application/json",
    }
    res = httpx.post(
        f"{settings.clova_speech_invoke_url}/recognizer/url",
        headers=headers,
        json={"url": audio_url, "language": _LANG_MAP.get(lang, "ko-KR"),
              "completion": "sync", "wordAlignment": True},
        timeout=1800,  # 최대 30분 대기 (긴 파일 대응)
    )
    if res.status_code != 200:
        raise STTError(f"stt failed: {res.status_code} {res.text[:200]}")
    data = res.json()
    if data.get("result") == "FAILED":
        raise STTError("clova reported FAILED")
    return normalize_segments(data)
