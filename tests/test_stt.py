from app.services import stt


def test_normalize_segments_maps_fields():
    raw = {"segments": [
        {"start": 0, "end": 1500, "text": "안녕하세요"},
        {"start": 1500, "end": 3000, "text": "오늘 강의"},
    ]}
    segs = stt.normalize_segments(raw)
    assert segs == [
        {"start_ms": 0, "end_ms": 1500, "text": "안녕하세요"},
        {"start_ms": 1500, "end_ms": 3000, "text": "오늘 강의"},
    ]


def test_transcribe_polls_until_done(monkeypatch):
    calls = {"n": 0}

    def fake_post(url, headers=None, json=None, timeout=None):
        class R:
            status_code = 200
            def json(self): return {"token": "T1"}
        return R()

    def fake_get(url, headers=None, timeout=None):
        calls["n"] += 1
        status = "COMPLETED" if calls["n"] >= 2 else "RUNNING"
        class R:
            status_code = 200
            def json(self):
                return {"status": status,
                        "segments": [{"start": 0, "end": 1000, "text": "hi"}]}
        return R()

    monkeypatch.setattr(stt.httpx, "post", fake_post)
    monkeypatch.setattr(stt.httpx, "get", fake_get)

    segs = stt.transcribe("https://signed/audio.mp3", poll_interval=0)
    assert segs[0]["text"] == "hi"
    assert calls["n"] >= 2
