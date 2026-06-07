from app.models import User, Lecture, Note, Question


def test_create_user_and_lecture(db_session):
    user = User(email="a@b.com", password="hash", name="Kim")
    db_session.add(user)
    db_session.commit()

    lec = Lecture(user_id=user.id, title="OS 강의", status="pending")
    db_session.add(lec)
    db_session.commit()

    assert user.id is not None
    assert lec.user_id == user.id
    assert lec.status == "pending"


def test_note_and_question(db_session):
    user = User(email="c@d.com", password="h", name="Lee")
    db_session.add(user); db_session.commit()
    lec = Lecture(user_id=user.id, title="t", status="done")
    db_session.add(lec); db_session.commit()

    note = Note(lecture_id=lec.id, section_index=0,
                section_title="intro", transcript="x", summary="y")
    q = Question(lecture_id=lec.id, question="Q1",
                 options=["a", "b"], answer="a")
    db_session.add_all([note, q]); db_session.commit()

    assert note.section_index == 0
    assert q.options == ["a", "b"]
