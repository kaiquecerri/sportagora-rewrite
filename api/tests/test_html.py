import pytest

from app.core.html import sanitize_html, visible_text
from app.schemas import EventCreate


def test_keeps_formatting():
    html = "<p>Oi <b>negrito</b> <i>it</i> <u>u</u></p><ul><li>a</li></ul><font size=\"5\">grande</font>"
    assert sanitize_html(html) == html


@pytest.mark.parametrize(
    ("bad", "must_not_contain"),
    [
        ("<script>alert(1)</script>ok", "script"),
        ("<img src=x onerror=alert(1)>ok", "onerror"),
        ('<a href="javascript:alert(1)">x</a>', "javascript"),
        ('<p onclick="x()">oi</p>', "onclick"),
        ('<p style="position:fixed">oi</p>', "style"),
        ("<iframe src='https://evil'></iframe>ok", "iframe"),
        ("<style>body{display:none}</style>ok", "display"),
        ('<font size="5" onmouseover="x()">a</font>', "onmouseover"),
        ("<!-- comentario -->ok", "comentario"),
    ],
)
def test_strips_dangerous_content(bad, must_not_contain):
    assert must_not_contain not in sanitize_html(bad).lower()


def test_links_get_safe_rel():
    out = sanitize_html('<a href="https://ok.com" target="_blank">x</a>')
    assert 'rel="noopener noreferrer nofollow"' in out and "target" not in out


def test_visible_text():
    assert visible_text("<p><br></p>") == ""
    assert visible_text("<p>&nbsp;</p>") == ""
    assert visible_text("<p>a</p>") == "a"


def _event(description):
    return {
        "sport_id": 1, "title": "Racha", "description": description,
        "starts_at": "2099-01-01T10:00:00Z", "ends_at": "2099-01-01T12:00:00Z",
        "address": {"uf": "SP", "city": "Barueri", "street": "Rua A"},
    }


def test_event_schema_sanitizes_description():
    e = EventCreate(**_event("<p>oi</p><script>x()</script>"))
    assert e.description == "<p>oi</p>"


@pytest.mark.parametrize("empty", ["<p><br></p>", "<script>x()</script>", "   ", "<p>&nbsp;</p>"])
def test_event_schema_rejects_description_without_visible_text(empty):
    with pytest.raises(ValueError):
        EventCreate(**_event(empty))
