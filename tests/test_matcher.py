from app.services.matcher import match_slides_to_segments


SLIDES = [
    {"index": 0, "title": "Process", "text": "process scheduling cpu"},
    {"index": 1, "title": "Memory", "text": "memory paging virtual"},
]


def test_segments_assigned_in_order():
    segments = [
        {"start_ms": 0, "end_ms": 1000, "text": "today process scheduling"},
        {"start_ms": 1000, "end_ms": 2000, "text": "cpu time slice"},
        {"start_ms": 2000, "end_ms": 3000, "text": "now memory paging"},
    ]
    sections = match_slides_to_segments(SLIDES, segments)
    by_index = {s["section_index"]: s for s in sections}
    assert "process scheduling" in by_index[0]["transcript"]
    assert "memory paging" in by_index[1]["transcript"]


def test_leading_unmatched_goes_to_other_section():
    segments = [
        {"start_ms": 0, "end_ms": 1000, "text": "hello everyone welcome"},
        {"start_ms": 1000, "end_ms": 2000, "text": "process scheduling start"},
    ]
    sections = match_slides_to_segments(SLIDES, segments)
    by_index = {s["section_index"]: s for s in sections}
    assert "hello everyone" in by_index[-1]["transcript"]
    assert by_index[-1]["section_title"] == "기타 설명"


def test_monotonic_no_backward_match():
    segments = [
        {"start_ms": 0, "end_ms": 1000, "text": "memory paging"},
        {"start_ms": 1000, "end_ms": 2000, "text": "process scheduling again"},
    ]
    sections = match_slides_to_segments(SLIDES, segments)
    by_index = {s["section_index"]: s for s in sections}
    assert "process scheduling again" in by_index[1]["transcript"]
    assert 0 not in by_index
