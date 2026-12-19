import html
import re
import time
from datetime import datetime

import httpx

from sources.common import html_to_text

SOURCE = "atos"
MAY_BE_EMPTY = True
BASE_URL = "https://jobs.atos.net"
SEARCH_URL = f"{BASE_URL}/search/?q=&locationsearch=Turkey&startrow={{start}}"
COMPANY = "Atos"
PAGE_SIZE = 25
DELAY_SECONDS = 1
ROW = re.compile(
    r'<tr class="data-row">.*?<a href="(/job/[^"]+/(\d+)/)" class="jobTitle-link">(.*?)</a>'
    r'.*?<td class="colLocation[^>]*>\s*<span class="jobLocation">(.*?)</span>'
    r'.*?<span class="jobDate">(.*?)</span>',
    re.S,
)
TOTAL = re.compile(r"Results\s*<b>[^<]*</b>\s*of\s*<b>(\d+)</b>")
DESCRIPTION = re.compile(r'<span class="jobdescription">(.*?)</span>\s*</div>', re.S)


def published_on(raw):
    return datetime.strptime(raw.strip(), "%b %d, %Y").date().isoformat()


def rows(client):
    found = []
    start = 0
    while True:
        page = client.get(SEARCH_URL.format(start=start)).text
        batch = ROW.findall(page)
        found.extend(batch)
        total = TOTAL.search(page)
        start += PAGE_SIZE
        if not batch or not total or start >= int(total.group(1)):
            return found
        time.sleep(DELAY_SECONDS)


def description(client, path):
    match = DESCRIPTION.search(client.get(f"{BASE_URL}{path}").text)
    return html_to_text(match.group(1)) if match else ""


def fetch_jobs():
    jobs = []
    with httpx.Client(headers={"User-Agent": "Mozilla/5.0"}, timeout=30, follow_redirects=True) as client:
        for path, job_id, title, location, published in rows(client):
            time.sleep(DELAY_SECONDS)
            jobs.append({
                "external_id": job_id,
                "title": html.unescape(title).strip(),
                "company": COMPANY,
                "job_type": None,
                "location": " ".join(html.unescape(location).split()),
                "url": f"{BASE_URL}{path}",
                "deadline": None,
                "description": f"Yayın tarihi: {published_on(published)}\n{description(client, path)}",
            })
    return jobs


if __name__ == "__main__":
    for job in fetch_jobs():
        print(f"{job['location']:<25}  {job['title'][:50]:<50}  {len(job['description'])}")
