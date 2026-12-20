import html
import re
import time

import httpx

SOURCE = "youthall"
LIST_URL = "https://www.youthall.com/tr/is-ilanlari/?page={page}"
HEADERS = {"User-Agent": "Mozilla/5.0 (ilan-takip; kisisel kullanim)"}
REQUEST_DELAY = 1
MAX_PAGES = 20
PARTIAL_LIST = True
APPLY_LABELS = {"Hemen Başvur", "Apply Now"}
LOCATION_LABELS = ("Çalışma Lokasyonları", "Working Locations")
DAYS_LEFT = re.compile(r"gün kaldı|Son \d+ gün|days? left|Last \d+ days?", re.I)
MANY_CITIES = 15

JOB_LINK = re.compile(r'<a href="https://www\.youthall\.com/(?:tr|en)/([^"/]+/[^"/]+_\d+)/">')
COMPANY = re.compile(r'class="jobs-content-logo" alt="([^"]*) logo"')
TITLE = re.compile(r"<h5>(.*?)</h5>", re.S)
TAG = re.compile(r'<i class="[^"]*fa-{icon}"></i>\s*([^<]+?)\s*</div>')


def page_lines(raw):
    text = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw, flags=re.S)
    text = re.sub(r"<br\s*/?>|</(p|li|div|h\d)>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", "", text)).replace("\xa0", " ")
    lines = (re.sub(r"\s+", " ", line).strip() for line in text.split("\n"))
    return [line for line in lines if line]


def first(pattern, text):
    match = pattern.search(text)
    return html.unescape(match.group(1).strip()) if match else None


def tag(icon, card):
    return first(re.compile(TAG.pattern.format(icon=icon)), card)


def parse_date(text):
    match = re.match(r"(\d{2})\.(\d{2})\.(\d{4})", text or "")
    return f"{match.group(3)}-{match.group(2)}-{match.group(1)}" if match else None


def value_after(lines, label):
    if label in lines:
        index = lines.index(label)
        if index + 1 < len(lines):
            return lines[index + 1]
    return None


def parse_cards(listing_html):
    cards = []
    for card in listing_html.split('<div class="jobs">')[1:]:
        link = JOB_LINK.search(card)
        if not link:
            continue
        cards.append(
            {
                "path": link.group(1),
                "company": first(COMPANY, card),
                "title": first(TITLE, card),
                "job_type": (tag("briefcase", card) or "").lower() or None,
                "deadline": parse_date(tag("clock", card)),
            }
        )
    return cards


def short_location(location):
    if location and location.count(",") + 1 >= MANY_CITIES:
        return f"Türkiye geneli ({location.count(',') + 1} şehir)"
    return location


def fetch_detail(client, path):
    lines = page_lines(client.get(f"https://www.youthall.com/tr/{path}/").text)
    apply_positions = [i for i, line in enumerate(lines) if line in APPLY_LABELS]
    if len(apply_positions) >= 2:
        body = lines[apply_positions[0] + 1 : apply_positions[1]]
        if body and DAYS_LEFT.search(body[-1]):
            body = body[:-1]
    else:
        body = []
    location = next((value_after(lines, label) for label in LOCATION_LABELS if label in lines), None)
    return {
        "description": "\n".join(body),
        "location": short_location(location),
    }


def fetch_jobs():
    cards = {}
    with httpx.Client(timeout=30, headers=HEADERS, follow_redirects=True) as client:
        for page in range(1, MAX_PAGES + 1):
            response = client.get(LIST_URL.format(page=page))
            response.raise_for_status()
            page_cards = parse_cards(response.text)
            if not page_cards:
                break
            for card in page_cards:
                cards.setdefault(card["path"], card)
            time.sleep(REQUEST_DELAY)

        jobs = []
        for path, card in cards.items():
            time.sleep(REQUEST_DELAY)
            detail = fetch_detail(client, path)
            jobs.append(
                {
                    "external_id": path,
                    "title": card["title"],
                    "company": card["company"],
                    "job_type": card["job_type"],
                    "location": detail["location"],
                    "url": f"https://www.youthall.com/tr/{path}/",
                    "deadline": card["deadline"],
                    "description": detail["description"],
                }
            )
    return jobs


if __name__ == "__main__":
    for job in fetch_jobs():
        print(f"{(job['job_type'] or '-'):<18} {(job['company'] or '-')[:22]:<22} {(job['location'] or '-')[:18]:<18} {job['deadline']}  {(job['title'] or '-')[:40]}  [{len(job['description'])} kr]")
