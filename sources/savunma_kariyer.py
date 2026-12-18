import httpx

from sources.common import html_to_text

SOURCE = "savunma_kariyer"
API_URL = "https://savunmakariyer.com/api/career-core/public/jobs"
JOB_URL = "https://savunmakariyer.com/ilanlar?selectedJob={id}"
PAGE_SIZE = 50

JOB_TYPES = {
    "INTERNSHIP": "staj",
    "FULL_TIME": "tam zamanlı",
    "PART_TIME": "yarı zamanlı",
    "SCHOLARSHIP": "burs / program",
    "ACTIVITY": "etkinlik",
}


def to_job(item):
    criteria = []
    if item.get("sectionCriteria"):
        criteria.append("Bölüm şartı: " + ", ".join(item["sectionCriteria"]))
    if item.get("gradeCriteria"):
        criteria.append("Sınıf şartı: " + ", ".join(item["gradeCriteria"]))
    if item.get("gradePointCriteria"):
        criteria.append(f"Not ortalaması şartı: {item['gradePointCriteria']}")
    description = "\n".join(criteria + [html_to_text(item.get("jobDescription"))])

    return {
        "external_id": item["id"],
        "title": item["jobTitle"].strip(),
        "company": item.get("companyName"),
        "job_type": JOB_TYPES.get(item.get("jobType"), item.get("jobType")),
        "location": item.get("jobLocation") or None,
        "url": item.get("redirectUrl") or JOB_URL.format(id=item["id"]),
        "deadline": (item.get("endDate") or "")[:10] or None,
        "description": description,
    }


def fetch_jobs():
    jobs = []
    page = 1
    with httpx.Client(timeout=30) as client:
        while True:
            response = client.post(API_URL, json={"page": page, "size": PAGE_SIZE})
            response.raise_for_status()
            data = response.json()["data"]
            jobs.extend(to_job(item) for item in data["content"])
            if page >= data["totalPages"]:
                return jobs
            page += 1


if __name__ == "__main__":
    for job in fetch_jobs():
        print(f"{job['job_type']:<15} {job['company'][:28]:<28} {job['location'] or '-':<10} {job['deadline']}  {job['title'][:50]}")
