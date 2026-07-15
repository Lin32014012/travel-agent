from desktop_app.text_format import bold_text, markdown_to_html, table_to_html


def test_markdown_html_escapes_untrusted_tags():
    rendered = markdown_to_html("**标题** <img src='file:///secret'>")

    assert "<b>标题</b>" in rendered
    assert "&lt;img" in rendered
    assert "<img" not in rendered


def test_bold_text_escapes_untrusted_name():
    rendered = bold_text("<script>alert(1)</script>")

    assert "<b" in rendered
    assert "&lt;script&gt;" in rendered
    assert "<script>" not in rendered


def test_table_html_renders_header_and_escapes_values():
    rendered = table_to_html([{"项目": "<script>x</script>", "费用": "100"}])

    assert "<th" in rendered
    assert "项目" in rendered
    assert "&lt;script&gt;" in rendered
    assert "<script>" not in rendered
