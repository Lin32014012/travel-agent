"""将模型文本安全转换为 Qt 可显示的富文本。"""

import html
import re


def markdown_to_html(text: str) -> str:
    """转义不可信 HTML，仅恢复应用支持的粗体 Markdown。"""
    escaped = html.escape(text or "")
    escaped = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", escaped)
    return escaped.replace("\n", "<br>")


def bold_text(text: str) -> str:
    """生成安全的粗体标题。"""
    return f"<b style='font-size:15px;'>{html.escape(text or '')}</b>"


def table_to_html(rows: list[dict[str, str]]) -> str:
    """将字典行渲染为带显式表头的安全 HTML 表格。"""
    if not rows:
        return ""

    headers = list(rows[0].keys())
    output = [
        '<table style="width:100%; border-collapse:collapse; font-size:14px;">',
        "<tr>",
    ]
    output.extend(
        '<th style="border:1px solid #eee; padding:8px 12px; text-align:left; '
        f'background:#f8f9fa; font-weight:bold; color:#333;">{html.escape(str(header))}</th>'
        for header in headers
    )
    output.append("</tr>")

    for row in rows:
        output.append("<tr>")
        output.extend(
            '<td style="border:1px solid #eee; padding:8px 12px; text-align:left;">'
            f'{html.escape(str(row.get(header, "")))}</td>'
            for header in headers
        )
        output.append("</tr>")

    output.append("</table>")
    return "".join(output)
