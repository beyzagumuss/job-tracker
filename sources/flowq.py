import re
import time

import httpx

from sources.common import SENIOR_TITLE, html_to_text

SOURCE = "flowq"
API_URL = "https://v2-api.flowq.com/api/public/"
JOB_URL = "https://jobs.flowq.com/tr/view/{link}"
HEADERS = {"User-Agent": "Mozilla/5.0 (ilan-takip; kisisel kullanim)", "Origin": "https://jobs.flowq.com"}
BOARDS = {
    "multinet": "Multinet",
}
REQUEST_DELAY = 1
OLDEST_YEAR = 2026
YEAR_IN_TITLE = re.compile(r"\b(20\d\d)\b")


def fetch_board(client, board):
    jobs, offset = [], 0
    while True:
        response = client.post(API_URL + "jobs", json={"board": board, "offset": offset})
        response.raise_for_status()
        data = response.json()
        jobs.extend(data["jobs"])
        if not data["jobs"] or len(jobs) >= data["job_count"]:
            return jobs
        offset += 1


def fetch_detail(client, link):
    response = client.post(API_URL + "job/detail?language=tr", json={"link": link, "is_internal": False})
    response.raise_for_status()
    return response.json()


def to_job(company, detail):
    template = detail.get("job_template") or {}
    day, month, year = (detail.get("date_open") or "..").split(".")
    description = [f"Yayın tarihi: {year}-{month}-{day}"] if year else []
    description.append(html_to_text(template.get("body")))
    return {
        "external_id": detail["link"],
        "title": detail["name"].strip(),
        "company": company,
        "job_type": None,
        "location": None,
        "url": JOB_URL.format(link=detail["link"]),
        "deadline": None,
        "description": "\n".join(description),
    }


def is_past_year(title):
    return any(int(year) < OLDEST_YEAR for year in YEAR_IN_TITLE.findall(title))


def fetch_jobs():
    jobs = []
    with httpx.Client(timeout=30, headers=HEADERS) as client:
        for board, company in BOARDS.items():
            for item in fetch_board(client, board):
                if SENIOR_TITLE.search(item["name"]) or is_past_year(item["name"]):
                    continue
                time.sleep(REQUEST_DELAY)
                detail = fetch_detail(client, item["link"])
                if detail.get("application_enabled"):
                    jobs.append(to_job(company, detail))
    return jobs


if __name__ == "__main__":
    for job in fetch_jobs():
        print(f"{job['company']:<10} {job['title'][:50]:<50} [{len(job['description'])} kr]  {job['url']}")
