import html
import re
import time

import httpx

SOURCE = "coderspace"
BASE_URL = "https://coderspace.io"
LIST_URL = BASE_URL + "/etkinlikler"
HEADERS = {"User-Agent": "Mozilla/5.0 (ilan-takip; kisisel kullanim)"}
SKIPPED_CATEGORIES = {"Meet-up", "Web3"}
REQUEST_DELAY = 1

MONTHS = {
    "Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6,
    "Temmuz": 7, "Ağustos": 8, "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12,
}

CARD_PATTERN = re.compile(
    r">([^<>]+)</span>\s*<div[^>]*>\s*<a href=\"(/etkinlikler/[^\"]+/)\"[^>]*>([^<]+)</a>"
)


def page_lines(raw):
    text = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw, flags=re.S)
    text = re.sub(r"<br\s*/?>|</(p|li|div|h\d)>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", "", text)).replace("\xa0", " ")
    lines = (re.sub(r"\s+", " ", line).strip() for line in text.split("\n"))
    return [line for line in lines if line and "{" not in line and "}" not in line]


def parse_date(text):
    match = re.match(r"(\d{1,2}) (\w+) (\d{4})", text or "")
    if not match or match.group(2) not in MONTHS:
        return None
    day, month, year = match.groups()
    return f"{year}-{MONTHS[month]:02d}-{int(day):02d}"


def value_after(lines, label):
    if label in lines:
        index = lines.index(label)
        if index + 1 < len(lines):
            return lines[index + 1]
    return None


def fetch_detail(client, path, title):
    lines = page_lines(client.get(BASE_URL + path).text)
    end = lines.index("Katılım Detayları") if "Katılım Detayları" in lines else len(lines)
    title_positions = [i for i, line in enumerate(lines[:end]) if line == title]
    start = title_positions[-1] + 1 if title_positions else 0
    details = lines[end:]
    return {
        "description": "\n".join(lines[start:end]),
        "deadline": parse_date(value_after(details, "Son Başvuru Tarihi")),
        "location": value_after(details, "Konum"),
        "company": value_after(details, "Şirket"),
    }


def fetch_jobs():
    jobs = []
    with httpx.Client(timeout=30, headers=HEADERS, follow_redirects=True) as client:
        listing = client.get(LIST_URL)
        listing.raise_for_status()
        for category, path, title in CARD_PATTERN.findall(listing.text):
            category, title = html.unescape(category.strip()), html.unescape(title.strip())
            if category in SKIPPED_CATEGORIES:
                continue
            time.sleep(REQUEST_DELAY)
            detail = fetch_detail(client, path, title)
            jobs.append(
                {
                    "external_id": path.strip("/").split("/")[-1],
                    "title": title,
                    "company": detail["company"],
                    "job_type": category.lower(),
                    "location": detail["location"],
                    "url": BASE_URL + path,
                    "deadline": detail["deadline"],
                    "description": detail["description"],
                }
            )
    return jobs


if __name__ == "__main__":
    for job in fetch_jobs():
        print(f"{job['job_type']:<20} {(job['company'] or '-')[:20]:<20} {(job['location'] or '-')[:18]:<18} {job['deadline']}  {job['title'][:45]}")
