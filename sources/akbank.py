import time
from datetime import datetime

import httpx

from sources.common import html_to_text

SOURCE = "akbank"
API_URL = "https://api.akbank.com/api/v1/crm/candidateportal/advert/{endpoint}"
JOB_URL = "https://kariyer.akbank.com/shared/advert-list/{id}"
COMPANY = "Akbank"
DELAY_SECONDS = 1
HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Origin": "https://kariyer.akbank.com",
    "Referer": "https://kariyer.akbank.com/",
}


def to_date(millis):
    return datetime.fromtimestamp(millis / 1000).date().isoformat() if millis else None


def description(item, detail):
    parts = [
        f"Deneyim: {item.get('experience') or '-'} ({item.get('experienceInterval') or '-'})",
        f"Çalışma şekli: {item.get('workType') or '-'}, {item.get('workModel') or '-'}",
        f"Birim: {item.get('businessUnit') or '-'}",
        html_to_text(detail.get("jobDescription")),
        "Aranan nitelikler:",
        html_to_text(detail.get("jobQualifications")),
    ]
    return "\n".join(part for part in parts if part)


def fetch_jobs():
    jobs = []
    with httpx.Client(headers=HEADERS, timeout=30) as client:
        items = client.post(API_URL.format(endpoint="list"), json={}).raise_for_status().json()
        for item in items:
            time.sleep(DELAY_SECONDS)
            detail = client.post(API_URL.format(endpoint="detail"), json={"id": item["id"]}).raise_for_status().json()
            jobs.append({
                "external_id": item["id"].lower(),
                "title": item["title"].strip(),
                "company": COMPANY,
                "job_type": (item.get("workType") or "").lower() or None,
                "location": item.get("city"),
                "url": JOB_URL.format(id=item["id"].lower()),
                "deadline": to_date(item.get("applicationDeadLine")),
                "description": description(item, detail),
            })
    return jobs


if __name__ == "__main__":
    for job in fetch_jobs():
        print(f"{job['deadline']}  {job['location'][:15]:<15}  {job['title'][:55]:<55}  {len(job['description'])}")
