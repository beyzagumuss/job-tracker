import html
import re
import time

import httpx

from sources.coderspace import page_lines, parse_date

SOURCE = "youthall_etkinlik"
BASE_URL = "https://www.youthall.com"
LIST_URL = BASE_URL + "/tr/etkinlikler/tumu"
HEADERS = {"User-Agent": "Mozilla/5.0 (ilan-takip; kisisel kullanim)"}
REQUEST_DELAY = 1
MAY_BE_EMPTY = True

CARD = re.compile(r'<article class="events-card">(.*?)</article>', re.S)
LINK = re.compile(r'href="(/tr/etkinlikler/[^"/]+/)"')
ORG = re.compile(r'class="events-card__org-name">([^<]+)<')
TITLE = re.compile(r'class="events-card__title">([^<]+)<')


def value_after(lines, label):
    if label in lines:
        index = lines.index(label)
        if index + 1 < len(lines):
            return lines[index + 1]
    return None


def parse_detail(raw):
    lines = page_lines(raw)
    body = []
    if "Etkinlik Detayları" in lines:
        start = lines.index("Etkinlik Detayları") + 1
        end = lines.index("Organizasyon") if "Organizasyon" in lines[start:] else start + 40
        body = lines[start:end]
    if "Sıkça Sorulan Sorular" in lines:
        start = lines.index("Sıkça Sorulan Sorular") + 1
        end = lines.index("Benzer Etkinlikler") if "Benzer Etkinlikler" in lines[start:] else start + 40
        body += ["", "Sıkça sorulan sorular:"] + lines[start:end]
    event_type = value_after(lines, "Etkinlik Türü")
    starts = value_after(lines, "Etkinlik Başlangıç")
    header = [f"Etkinlik türü: {event_type}" if event_type else None,
              f"Etkinlik başlangıcı: {starts}" if starts else None,
              "Youthall bu etkinliği kapalı gösteriyor." if "Etkinlik Kapandı." in lines else None]
    return {
        "deadline": parse_date(value_after(lines, "Son Başvuru")),
        "location": value_after(lines, "Lokasyon"),
        "job_type": event_type,
        "description": "\n".join([h for h in header if h] + body),
    }


def fetch_jobs():
    jobs = []
    with httpx.Client(timeout=30, headers=HEADERS, follow_redirects=True) as client:
        response = client.get(LIST_URL)
        response.raise_for_status()
        seen = set()
        for card in CARD.findall(response.text):
            link = LINK.search(card)
            title = TITLE.search(card)
            if not link or not title or link.group(1) in seen:
                continue
            path = link.group(1)
            seen.add(path)
            org = ORG.search(card)
            time.sleep(REQUEST_DELAY)
            detail = client.get(BASE_URL + path)
            detail.raise_for_status()
            jobs.append({
                "external_id": path.strip("/").split("/")[-1],
                "title": html.unescape(title.group(1).strip()),
                "company": html.unescape(org.group(1).strip()) if org else None,
                "url": BASE_URL + path,
                **parse_detail(detail.text),
            })
    return jobs


if __name__ == "__main__":
    for job in fetch_jobs():
        print(job["deadline"], "|", job["company"], "|", job["title"], "|", job["location"], "|", job["job_type"])
