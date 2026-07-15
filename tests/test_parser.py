from api.parser import parse_travel_markdown


def test_cost_table_skips_separator_and_preserves_headers():
    markdown = "## 费用估算\n" "| 项目 | 经济 | 舒适 |\n" "|---|---|---|\n" "| 住宿 | 100 | 300 |"

    result = parse_travel_markdown(markdown)

    assert result["cost_table"] == [{"项目": "住宿", "经济": "100", "舒适": "300"}]


def test_duplicate_sections_are_merged():
    markdown = "## 提醒\n第一条\n## 提醒\n第二条"

    result = parse_travel_markdown(markdown)

    assert "第一条" in result["tips"]
    assert "第二条" in result["tips"]
    assert "第一条" in result["raw_sections"]["提醒"]
    assert "第二条" in result["raw_sections"]["提醒"]
