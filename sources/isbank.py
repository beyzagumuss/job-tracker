import hashlib
import ssl

import httpx
import truststore

from sources.coderspace import page_lines

SOURCE = "isbank"
LIST_URL = "https://ik.isbank.com.tr/is-ilanlari-listesi"
HEADERS = {"User-Agent": "Mozilla/5.0 (ilan-takip; kisisel kullanim)"}
SECTION_START = "TÜM İLANLAR"
SECTION_END = "KARİYER İPUÇLARI"
NO_JOBS_TEXT = "aktif bir işe alım ilanı bulunmamaktadır"
MAY_BE_EMPTY = True


def listing_section(lines):
    if SECTION_START not in lines:
        raise ValueError(f"'{SECTION_START}' başlığı bulunamadı, sayfa yapısı değişmiş olabilir")
    start = lines.index(SECTION_START) + 1
    end = lines.index(SECTION_END, start) if SECTION_END in lines[start:] else len(lines)
    return lines[start:end]


def fetch_jobs():
    context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    with httpx.Client(timeout=30, headers=HEADERS, verify=context, follow_redirects=True) as client:
        response = client.get(LIST_URL)
        response.raise_for_status()
    section = listing_section(page_lines(response.text))
    text = "\n".join(section)
    if NO_JOBS_TEXT in text:
        return []
    return [
        {
            "external_id": hashlib.sha1(text.encode("utf-8")).hexdigest()[:16],
            "title": "İş Bankası ilan sayfasında yeni ilan(lar) yayında",
            "company": "Türkiye İş Bankası",
            "job_type": "ilan sayfası değişti",
            "location": None,
            "url": LIST_URL,
            "deadline": None,
            "description": text,
        }
    ]


if __name__ == "__main__":
    jobs = fetch_jobs()
    print(f"{len(jobs)} kayıt")
    for job in jobs:
        print(job["title"])
        print(job["description"][:500])
