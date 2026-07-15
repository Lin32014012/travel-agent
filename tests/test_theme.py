from desktop_app.theme import APP_STYLESHEET, COLORS


def test_theme_exposes_travel_magazine_tokens_and_selectors():
    assert COLORS == {
        "navy": "#123B5D",
        "teal": "#16A085",
        "coral": "#FF7A59",
        "mist": "#F4F7FB",
        "border": "#DCE5EC",
        "text": "#34495E",
        "muted": "#718096",
    }

    for selector in (
        "#heroCard",
        "#sectionCard",
        "#accent",
        "#summaryChip",
        "#historyList",
    ):
        assert selector in APP_STYLESHEET
