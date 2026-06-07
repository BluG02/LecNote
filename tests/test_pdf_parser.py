from app.services.pdf_parser import extract_slides


def test_extract_slides_returns_text_per_page():
    slides = extract_slides("tests/fixtures/sample.pdf")
    assert len(slides) == 2
    assert slides[0]["index"] == 0
    assert "Process" in slides[0]["text"]
    assert "Memory" in slides[1]["text"]


def test_slide_title_is_first_line():
    slides = extract_slides("tests/fixtures/sample.pdf")
    assert slides[0]["title"] == "Process Scheduling"
