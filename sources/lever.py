import httpx

from sources.common import SENIOR_TITLE, html_to_text

SOURCE = "lever"
API_URL = "https://api.lever.co/v0/postings/{slug}?mode=json"
COMPANIES = {
    "trendyol": "Trendyol",
    "insiderone": "Insider One",
    "commencis": "Commencis",
}
COUNTRY = "TR"


def to_job(company, item):
    categories = item.get("categories") or {}
    parts = []
    if categories.get("team"):
        parts.append(f"Ekip: {categories['team']}")
    if item.get("workplaceType"):
        parts.append(f"Çalışma şekli: {item['workplaceType']}")
    parts.append(item.get("descriptionPlain") or "")
    for section in item.get("lists") or []:
        parts.append(section.get("text", ""))
        parts.append(html_to_text(section.get("content")))
    parts.append(item.get("additionalPlain") or "")

    return {
        "external_id": item["id"],
        "title": item["text"].strip(),
        "company": company,
        "job_type": (categories.get("commitment") or "").lower() or None,
        "location": ", ".join(categories.get("allLocations") or []) or categories.get("location"),
        "url": item["hostedUrl"],
        "deadline": None,
        "description": "\n".join(p.strip() for p in parts if p and p.strip()),
    }


def fetch_jobs():
    jobs = []
    with httpx.Client(timeout=30) as client:
        for slug, company in COMPANIES.items():
            response = client.get(API_URL.format(slug=slug))
            response.raise_for_status()
            jobs.extend(
                to_job(company, item)
                for item in response.json()
                if item.get("country") == COUNTRY and not SENIOR_TITLE.search(item["text"])
            )
    return jobs


if __name__ == "__main__":
    for job in fetch_jobs():
        print(f"{(job['job_type'] or '-'):<12} {job['company']:<12} {(job['location'] or '-')[:22]:<22} {job['title'][:50]}  [{len(job['description'])} kr]")
