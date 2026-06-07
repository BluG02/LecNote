from app.services import storage


class FakeS3:
    def __init__(self):
        self.uploaded = []

    def upload_fileobj(self, fileobj, bucket, key):
        self.uploaded.append((bucket, key))

    def generate_presigned_url(self, op, Params, ExpiresIn):
        return f"https://signed/{Params['Key']}?e={ExpiresIn}"


def test_upload_returns_key(monkeypatch):
    fake = FakeS3()
    monkeypatch.setattr(storage, "_client", lambda: fake)
    import io
    key = storage.upload_fileobj(io.BytesIO(b"data"), "audio/x.mp3")
    assert key == "audio/x.mp3"
    assert fake.uploaded[0][1] == "audio/x.mp3"


def test_presigned_url(monkeypatch):
    fake = FakeS3()
    monkeypatch.setattr(storage, "_client", lambda: fake)
    url = storage.presigned_url("audio/x.mp3")
    assert url.startswith("https://signed/audio/x.mp3")
