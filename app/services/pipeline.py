import io
import tempfile
import httpx

from app.config import settings
from app.models import Lecture, Note, Question
from app.services import storage, stt, generator
from app.services.pdf_parser import extract_slides, is_image_pdf, render_slide_images
from app.services.matcher import match_slides_to_segments
from app.services.ocr import ocr_pdf, OCRError


def _download_pdf(url: str) -> str:
    res = httpx.get(url, timeout=60)
    res.raise_for_status()
    fd = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    fd.write(res.content)
    fd.close()
    return fd.name


def process_lecture(lecture_id: int, db) -> None:
    lec = db.get(Lecture, lecture_id)
    if lec is None:
        return
    try:
        lec.status = "processing"
        db.commit()

        audio_url = storage.presigned_url(lec.audio_url)
        segments = stt.transcribe(audio_url, lang=lec.source_lang)

        pdf_local = _download_pdf(storage.presigned_url(lec.pdf_url))
        slides = extract_slides(pdf_local)

        slide_image_keys: dict[int, str] = {}
        try:
            for i, img_bytes in enumerate(render_slide_images(pdf_local)):
                key = f"slides/{lec.id}/{i}.png"
                storage.upload_fileobj(io.BytesIO(img_bytes), key)
                slide_image_keys[i] = key
        except Exception:
            pass

        if is_image_pdf(slides):
            if settings.clova_ocr_invoke_url:
                try:
                    slides = ocr_pdf(pdf_local)
                except OCRError:
                    slides = []
            else:
                slides = []

        if slides:
            sections = match_slides_to_segments(slides, segments)
        else:
            sections = [{"section_index": -1, "section_title": "전체 내용",
                         "transcript": " ".join(s["text"] for s in segments)}]

        summaries = []
        for sec in sections:
            summary = (generator.summarize(sec["transcript"], output_lang=lec.output_lang)
                       if sec["transcript"] else "")
            db.add(Note(lecture_id=lec.id, section_index=sec["section_index"],
                        section_title=sec["section_title"],
                        slide_text=sec.get("slide_text", ""),
                        slide_image_key=slide_image_keys.get(sec["section_index"], ""),
                        transcript=sec["transcript"], summary=summary))
            if summary:
                summaries.append(summary)

        for q in generator.generate_questions(" ".join(summaries), count=5,
                                              output_lang=lec.output_lang):
            db.add(Question(lecture_id=lec.id, question=q["question"],
                            options=q["options"], answer=q["answer"]))

        lec.status = "done"
        db.commit()
    except Exception as e:
        db.rollback()
        lec = db.get(Lecture, lecture_id)
        lec.status = "failed"
        lec.error_msg = str(e)[:500]
        db.commit()
