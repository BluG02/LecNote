import uuid
from fastapi import (
    APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks, Body
)
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models import Lecture, Note, Question, User
from app.deps import get_current_user
from app.services import storage
from app.services.pipeline import process_lecture

router = APIRouter(prefix="/api", tags=["lectures"])

AUDIO_TYPES = {"audio/mpeg", "audio/wav", "audio/x-wav"}
PDF_TYPES = {"application/pdf"}
LANGS = {"ko", "en"}


def _enqueue(lecture_id: int):
    """백그라운드에서 새 DB 세션으로 파이프라인 실행."""
    db = SessionLocal()
    try:
        process_lecture(lecture_id, db)
    finally:
        db.close()


@router.post("/lectures")
def create_lecture(
    background: BackgroundTasks,
    title: str = Form(...),
    audio: UploadFile = File(...),
    pdf: UploadFile = File(...),
    source_lang: str = Form("ko"),
    output_lang: str = Form("ko"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if audio.content_type not in AUDIO_TYPES:
        raise HTTPException(status_code=400, detail="audio must be mp3/wav")
    if pdf.content_type not in PDF_TYPES:
        raise HTTPException(status_code=400, detail="pdf only")
    if source_lang not in LANGS or output_lang not in LANGS:
        raise HTTPException(status_code=400, detail="lang must be ko/en")

    audio_key = f"audio/{uuid.uuid4().hex}_{audio.filename}"
    pdf_key = f"pdf/{uuid.uuid4().hex}_{pdf.filename}"
    storage.upload_fileobj(audio.file, audio_key)
    storage.upload_fileobj(pdf.file, pdf_key)

    lec = Lecture(user_id=user.id, title=title, status="pending",
                  audio_url=audio_key, pdf_url=pdf_key,
                  source_lang=source_lang, output_lang=output_lang)
    db.add(lec); db.commit(); db.refresh(lec)

    background.add_task(_enqueue, lec.id)
    return {"id": lec.id, "status": lec.status}


def _owned_lecture(lecture_id: int, db: Session, user: User) -> Lecture:
    lec = db.get(Lecture, lecture_id)
    if not lec or lec.user_id != user.id:
        raise HTTPException(status_code=404, detail="not found")
    return lec


@router.get("/lectures/{lecture_id}/status")
def lecture_status(lecture_id: int, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    lec = _owned_lecture(lecture_id, db, user)
    return {"status": lec.status, "error": lec.error_msg}


@router.get("/lectures/{lecture_id}")
def lecture_result(lecture_id: int, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    lec = _owned_lecture(lecture_id, db, user)
    notes = db.query(Note).filter_by(lecture_id=lec.id).order_by(Note.section_index).all()
    questions = db.query(Question).filter_by(lecture_id=lec.id).all()
    return {
        "title": lec.title, "status": lec.status,
        "notes": [{"id": n.id, "section_index": n.section_index, "section_title": n.section_title,
                   "slide_text": n.slide_text,
                   "slide_image_url": storage.presigned_url(n.slide_image_key) if n.slide_image_key else "",
                   "summary": n.summary, "transcript": n.transcript,
                   "memo": n.memo or ""} for n in notes],
        "questions": [{"id": q.id, "question": q.question,
                       "options": q.options, "answer": q.answer} for q in questions],
    }


@router.patch("/lectures/{lecture_id}/notes/{note_id}/memo")
def update_note_memo(lecture_id: int, note_id: int,
                     memo: str = Body(..., embed=True),
                     db: Session = Depends(get_db),
                     user: User = Depends(get_current_user)):
    lec = _owned_lecture(lecture_id, db, user)
    note = db.get(Note, note_id)
    if not note or note.lecture_id != lec.id:
        raise HTTPException(status_code=404, detail="not found")
    note.memo = memo
    db.commit()
    return {"ok": True}


@router.delete("/lectures/{lecture_id}")
def delete_lecture(lecture_id: int, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    lec = _owned_lecture(lecture_id, db, user)
    db.delete(lec)
    db.commit()
    return {"ok": True}


@router.get("/my-lectures")
def my_lectures(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(Lecture).filter_by(user_id=user.id).order_by(Lecture.id.desc()).all()
    return [{"id": r.id, "title": r.title, "status": r.status,
             "created_at": r.created_at.isoformat() if r.created_at else None} for r in rows]
