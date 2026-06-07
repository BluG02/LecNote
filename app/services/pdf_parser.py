import pypdfium2 as pdfium
from pypdf import PdfReader


def render_slide_images(pdf_path: str) -> list[bytes]:
    """각 페이지를 PNG bytes 로 렌더링해서 반환."""
    doc = pdfium.PdfDocument(pdf_path)
    result = []
    for page in doc:
        bitmap = page.render(scale=1.5)
        pil_img = bitmap.to_pil()
        import io as _io
        buf = _io.BytesIO()
        pil_img.save(buf, format="PNG")
        result.append(buf.getvalue())
    doc.close()
    return result


def extract_slides(pdf_path: str) -> list[dict]:
    """각 페이지를 {index, title, text} 로 추출.
    텍스트가 거의 없으면(이미지형 PDF) text는 빈 문자열 → 호출측이 OCR 폴백 판단.
    """
    reader = PdfReader(pdf_path)
    slides = []
    for i, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
        title = text.splitlines()[0].strip() if text else ""
        slides.append({"index": i, "title": title, "text": text})
    return slides


def is_image_pdf(slides: list[dict], min_chars: int = 10) -> bool:
    """모든 슬라이드 텍스트가 임계치 미만이면 이미지형으로 판단."""
    return all(len(s["text"]) < min_chars for s in slides)
