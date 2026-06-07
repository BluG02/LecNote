from app.services import generator


def test_summarize_calls_studio(monkeypatch):
    def fake_chat(prompt):
        return "요약된 내용"
    monkeypatch.setattr(generator, "_chat", fake_chat)
    assert generator.summarize("긴 본문") == "요약된 내용"


def test_generate_questions_parses_json(monkeypatch):
    payload = (
        '[{"question":"Q1","options":["a","b","c","d"],"answer":"a"},'
        '{"question":"Q2","options":null,"answer":"42"}]'
    )
    monkeypatch.setattr(generator, "_chat", lambda prompt: payload)
    qs = generator.generate_questions("본문", count=2)
    assert len(qs) == 2
    assert qs[0]["options"] == ["a", "b", "c", "d"]
    assert qs[1]["options"] is None
    assert qs[1]["answer"] == "42"


def test_generate_questions_handles_bad_json(monkeypatch):
    monkeypatch.setattr(generator, "_chat", lambda prompt: "not json")
    assert generator.generate_questions("본문") == []
