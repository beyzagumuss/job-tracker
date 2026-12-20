import re
import time

import httpx

from sources.coderspace import page_lines

SOURCE = "turkcell"
BASE_URL = "https://kariyerim.turkcell.com.tr"
HEADERS = {"User-Agent": "Mozilla/5.0 (ilan-takip; kisisel kullanim)"}
REQUEST_DELAY = 1
KNOWN_PAGES = ("/genc-yetenek", "/talent-camp", "/gncytnkstaj")
PROGRAM_LINK = re.compile(r'href="(/(?:[a-z0-9\-]*(?:gncytnk|talent|staj|genc-yetenek)[a-z0-9\-]*))"', re.I)
NOISE = ("RegisterSod", "accessible mode", "Animations", "Skip ", "browser", "Update Browser", "Ignore",
         "secured browser", "Site Haritası", "Kapat", "Bir hata oluştu.")


def page_text(raw):
    lines = [line for line in page_lines(raw) if not any(n in line for n in NOISE)]
    if "PageContent" in lines:
        lines = lines[lines.index("PageContent") + 1:]
    return lines


def title_of(raw, path):
    match = re.search(r"<title>\s*([^<]+?)\s*</title>", raw)
    return match.group(1).strip() if match else path.strip("/")


def fetch_jobs():
    jobs = []
    with httpx.Client(timeout=30, headers=HEADERS, follow_redirects=True) as client:
        pages = list(KNOWN_PAGES)
        index = 0
        while index < len(pages):
            path = pages[index]
            index += 1
            if index > 1:
                time.sleep(REQUEST_DELAY)
            response = client.get(BASE_URL + path)
            if response.status_code == 404:
                continue
            response.raise_for_status()
            raw = response.text
            for link in PROGRAM_LINK.findall(raw):
                if link.lower() not in {p.lower() for p in pages}:
                    pages.append(link)
            open_now = "Hemen Başvur" in raw
            lines = page_text(raw)
            note = [] if open_now else ["Sayfada başvuru butonu görünmüyor, başvuru şu an kapalı olabilir."]
            jobs.append({
                "external_id": path.strip("/").lower(),
                "title": title_of(raw, path),
                "company": "Turkcell",
                "job_type": "program",
                "location": "İstanbul",
                "url": BASE_URL + path,
                "deadline": None,
                "description": "\n".join(note + lines[:120]),
            })
    return jobs


if __name__ == "__main__":
    for job in fetch_jobs():
        print(job["external_id"], "|", job["title"], "|", job["description"][:120].replace("\n", " / "))
