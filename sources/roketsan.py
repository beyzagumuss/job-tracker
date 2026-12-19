import html
import re
import time
from datetime import datetime

import httpx

from sources.common import html_to_text

SOURCE = "roketsan"
BASE_URL = "https://kariyer.roketsan.com.tr"
LIST_URL = f"{BASE_URL}/jobs"
COMPANY = "ROKETSAN"
DELAY_SECONDS = 1
ROW = re.compile(
    r'<a href="(/[^"]+)\.job" class="PL">(.*?)</a>(?:<span class=location>(.*?)</span>)?.*?<td align="center">\s*([\d.]+)',
    re.S,
)


def published_on(raw):
    return datetime.strptime(raw, "%d.%m.%Y").date().isoformat()


def description(client, path):
    lines = [line.strip() for line in html_to_text(client.get(f"{BASE_URL}{path}.job").text).splitlines() if line.strip()]
    start = next((i for i, line in enumerate(lines) if line.startswith("Çalışma Yeri")), None)
    if start is None:
        return ""
    end = next((i for i in range(start, len(lines)) if lines[i] == "İlana Başvur"), len(lines))
    return "\n".join(lines[start:end])


def fetch_jobs():
    jobs = []
    with httpx.Client(headers={"User-Agent": "Mozilla/5.0"}, timeout=30, follow_redirects=True) as client:
        rows = ROW.findall(client.get(LIST_URL).text)
        for path, title, location, published in rows:
            time.sleep(DELAY_SECONDS)
            jobs.append({
                "external_id": path.strip("/"),
                "title": html.unescape(title).strip(),
                "company": COMPANY,
                "job_type": None,
                "location": html.unescape(location).strip() or None,
                "url": f"{BASE_URL}{path}.job",
                "deadline": None,
                "description": f"Yayın tarihi: {published_on(published)}\n{description(client, path)}",
            })
    return jobs


if __name__ == "__main__":
    for job in fetch_jobs():
        print(f"{job['location'] or '-':<10}  {job['title'][:60]:<60}  {len(job['description'])}")
