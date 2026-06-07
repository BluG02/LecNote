from app.services import pipeline
from app.models import Lecture, Note, Question


def test_process_lecture_full_flow(db_session, monkeypatch):
    lec = Lecture(user_id=1, title="t", status="pending",
                  audio_url="audio/a.mp3", pdf_url="pdf/p.pdf")
    db_session.add(lec); db_session.commit()

    monkeypatch.setattr(pipeline.storage, "presigned_url", lambda k: f"https://s/{k}")
    monkeypatch.setattr(pipeline.stt, "transcribe",
                        lambda url, **kw: [{"start_ms": 0, "end_ms": 1000,
                                            "text": "process scheduling"}])
    monkeypatch.setattr(pipeline, "_download_pdf", lambda url: "tests/fixtures/sample.pdf")
    monkeypatch.setattr(pipeline.generator, "summarize", lambda t, output_lang="ko": "요약")
    monkeypatch.setattr(pipeline.generator, "generate_questions",
                        lambda t, count=3, output_lang="ko": [{"question": "Q", "options": None, "answer": "A"}])

    pipeline.process_lecture(lec.id, db_session)

    db_session.refresh(lec)
    assert lec.status == "done"
    assert db_session.query(Note).filter_by(lecture_id=lec.id).count() >= 1
    assert db_session.query(Question).filter_by(lecture_id=lec.id).count() == 1


def test_process_lecture_marks_failed_on_error(db_session, monkeypatch):
    lec = Lecture(user_id=1, title="t", status="pending",
                  audio_url="audio/a.mp3", pdf_url="pdf/p.pdf")
    db_session.add(lec); db_session.commit()

    monkeypatch.setattr(pipeline.storage, "presigned_url", lambda k: "x")
    def boom(url, **kw): raise RuntimeError("stt down")
    monkeypatch.setattr(pipeline.stt, "transcribe", boom)

    pipeline.process_lecture(lec.id, db_session)
    db_session.refresh(lec)
    assert lec.status == "failed"
    assert "stt down" in lec.error_msg
