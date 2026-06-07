import base64
import uuid

import httpx

from app.config import settings


class OCRError(Exception):
    pass


def ocr_pdf(pdf_path: str) -> list[dict]:
    """이미지형 PDF를 CLOVA OCR로 텍스트 추출. extract_slides()와 동일한 형식 반환."""
    with open(pdf_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode()

    payload = {
        "version": "V2",
        "requestId": uuid.uuid4().hex,
        "timestamp": 0,
        "images": [{"format": "pdf", "name": "lecture", "data": encoded}],
    }
    res = httpx.post(
        settings.clova_ocr_invoke_url,
        json=payload,
        headers={"X-OCR-SECRET": settings.clova_ocr_secret, "Content-Type": "application/json"},
        timeout=120,
    )
    if res.status_code != 200:
        raise OCRError(f"OCR API {res.status_code}: {res.text[:200]}")

    pages: dict[int, list[str]] = {}
    for img in res.json().get("images", []):
        page_num = img.get("page", 1) - 1  # 0-indexed
        words = [f["inferText"] for f in img.get("fields", []) if f.get("inferText")]
        pages.setdefault(page_num, []).extend(words)

    return [
        {"index": idx, "title": words[0] if words else "", "text": " ".join(words)}
        for idx, words in sorted(pages.items())
    ]
