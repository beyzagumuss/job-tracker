import html
import re

SENIOR_TITLE = re.compile(
    r"\b(senior|sr\.?|lead|head|manager|director|principal|staff|kıdemli|yönetici\w*|lider\w*)\b", re.I
)


def html_to_text(raw):
    text = re.sub(r"<br\s*/?>|</p>|</li>|</div>|</h\d>", "\n", raw or "")
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).replace("\xa0", " ")
    return re.sub(r"\n\s*\n+", "\n", text).strip()
