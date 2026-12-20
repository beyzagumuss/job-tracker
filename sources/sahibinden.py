import html
import re
import time

import httpx

from sources.common import html_to_text

SOURCE = "sahibinden"
MAY_BE_EMPTY = True
BASE_URL = "https://s-kariyer.com"
TILES_URL = f"{BASE_URL}/tile-search-results/?q=&startrow={{start}}"
COMPANY = "sahibinden.com"
PAGE_SIZE = 12
MAX_PAGES = 20
DELAY_SECONDS = 1
TILE = re.compile(r'class="jobTitle-link[^"]*"[^>]*href="(/job/[^"]+/(\d+)/)">\s*(.*?)\s*</a>', re.S)
LOCATION = re.compile(r'itemprop="streetAddress" content="([^"]*)"')
POSTED = re.compile(r'itemprop="datePosted" content="([^"]*)"')
DESCRIPTION = re.compile(r'<span class="jobdescription">(.*?)</span>\s*</div>', re.S)


def tiles(client):
    found = {}
    for page in range(MAX_PAGES):
        batch = TILE.findall(client.get(TILES_URL.format(start=page * PAGE_SIZE)).text)
        new = [tile for tile in batch if tile[1] not in found]
        if not new:
            break
        for path, job_id, title in new:
            found[job_id] = (path, title)
        time.sleep(DELAY_SECONDS)
    return found


def fetch_jobs():
    jobs = []
    with httpx.Client(headers={"User-Agent": "Mozilla/5.0"}, timeout=30, follow_redirects=True) as client:
        for job_id, (path, title) in tiles(client).items():
            time.sleep(DELAY_SECONDS)
            page = client.get(f"{BASE_URL}{path}").text
            location = LOCATION.search(page)
            posted = POSTED.search(page)
            body = DESCRIPTION.search(page)
            jobs.append({
                "external_id": job_id,
                "title": html.unescape(title).strip(),
                "company": COMPANY,
                "job_type": None,
                "location": html.unescape(location.group(1)) if location else None,
                "url": f"{BASE_URL}{path}",
                "deadline": None,
                "description": "\n".join(part for part in [
                    f"Yayın tarihi: {posted.group(1)}" if posted else "",
                    html_to_text(body.group(1)) if body else "",
                ] if part),
            })
    return jobs


if __name__ == "__main__":
    for job in fetch_jobs():
        print(f"{job['location'] or '-':<15}  {job['title'][:55]:<55}  {len(job['description'])}")
