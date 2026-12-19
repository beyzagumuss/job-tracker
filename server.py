from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from mcp.server import MCPServer

import db

Status = Literal["sonra_bak", "basvurdum", "ilgilenmiyorum"]
Verdict = Literal["uygun", "emin_degil", "uygun_degil"]

PROFILE_PATH = Path(__file__).parent / "profil.md"

server = MCPServer(
    name="ilan-takip",
    instructions=(
        "Kullanıcının iş/staj ilanı takip sistemi. Kullanıcı yeni ilanları sorduğunda "
        "get_unseen_jobs aracını çağır, dönen profile göre ilanları ✅ / ❓ / ❌ diye grupla "
        "ve profildeki özet formatına uy. Özeti gösterdikten sonra gösterdiğin bütün "
        "ilanlar (❌ dahil) için save_evaluations aracını çağır: ✅ = 'uygun', "
        "❓ = 'emin_degil', ❌ = 'uygun_degil', gerekçe özette yazdığın tek cümle olsun. "
        "Kullanıcı bir ilana başvurduğunu, ilgilenmediğini ya da sonra bakacağını söylerse "
        "ilanı search_jobs ile bul ve set_status ile durumunu güncelle. Birden fazla ilan "
        "eşleşirse hangisi olduğunu kullanıcıya sor. Kullanıcı bakmadığı, sonra bakacağı ya da "
        "başvurduğu ilanları sorarsa get_jobs_by_status aracını kullan."
    ),
)


@server.tool(
    description=(
        "Henüz kullanıcıya gösterilmemiş ilanları, kullanıcının profilini ve her kaynağın "
        "son tarama durumunu döndürür. Son başvuru tarihi geçmiş ilanlar listeye girmez."
    )
)
def get_unseen_jobs() -> dict:
    conn = db.connect()
    today = date.today().isoformat()
    jobs, expired = [], []
    for job in db.unseen_jobs(conn):
        if job["deadline"] and job["deadline"] < today:
            expired.append(job["id"])
            continue
        jobs.append(
            {
                "id": job["id"],
                "kaynak": job["source"],
                "baslik": job["title"],
                "sirket": job["company"],
                "tur": job["job_type"],
                "sehir": job["location"],
                "son_basvuru": job["deadline"],
                "link": job["url"],
                "aciklama": job["description"] or "",
            }
        )
    db.mark_seen(conn, expired)
    runs = db.last_runs(conn)
    conn.close()
    return {
        "profil": PROFILE_PATH.read_text(encoding="utf-8"),
        "ilanlar": jobs,
        "suresi_gecmis_atlanan": len(expired),
        "son_taramalar": runs,
    }


class Evaluation(BaseModel):
    id: int
    verdict: Verdict
    reason: str


@server.tool(
    description=(
        "Claude'un ilanlar hakkındaki kararını ve tek cümlelik gerekçesini kaydeder. "
        "İlanlar gösterildi olarak işaretlenir; 'uygun' ve 'emin_degil' olanlar durumu "
        "boşsa 'sonra_bak' durumuna alınır. Kullanıcının arayüzü bu kararları gösterir."
    )
)
def save_evaluations(evaluations: list[Evaluation]) -> str:
    conn = db.connect()
    try:
        saved = db.save_evaluations(conn, [e.model_dump() for e in evaluations])
    finally:
        conn.close()
    return f"{saved} ilanın değerlendirmesi kaydedildi."


def short_job(job):
    return {
        "id": job["id"],
        "baslik": job["title"],
        "sirket": job["company"],
        "sehir": job["location"],
        "son_basvuru": job["deadline"],
        "link": job["url"],
        "durum": job["status"],
    }


@server.tool(description="Verilen id'lerdeki ilanları 'gösterildi' olarak işaretler, bir dahaki sefere tekrar gelmezler.")
def mark_seen(ids: list[int]) -> str:
    conn = db.connect()
    db.mark_seen(conn, ids)
    conn.close()
    return f"{len(ids)} ilan gösterildi olarak işaretlendi."


@server.tool(
    description=(
        "Verilen id'lerdeki ilanların durumunu değiştirir. Durum şunlardan biri olmalı: "
        "'sonra_bak' (kullanıcı henüz bakmadı, tekrar gösterilecek), 'basvurdum' "
        "(kullanıcı başvurdu), 'ilgilenmiyorum' (bir daha gösterilmeyecek)."
    )
)
def set_status(ids: list[int], status: Status) -> str:
    conn = db.connect()
    try:
        changed = db.set_status(conn, ids, status)
    finally:
        conn.close()
    return f"{changed} ilanın durumu '{status}' yapıldı."


@server.tool(
    description=(
        "Belirli bir durumdaki ilanları son başvuru tarihine göre sıralı döndürür. "
        "Durum: 'sonra_bak', 'basvurdum' ya da 'ilgilenmiyorum'. 'sonra_bak' listesinde "
        "son başvuru tarihi geçmiş ilanlar ayrıca sayılır, listeye girmez."
    )
)
def get_jobs_by_status(status: Status) -> dict:
    conn = db.connect()
    jobs = db.jobs_by_status(conn, status)
    conn.close()
    today = date.today().isoformat()
    expired = [j for j in jobs if status == "sonra_bak" and j["deadline"] and j["deadline"] < today]
    return {
        "ilanlar": [short_job(j) for j in jobs if j not in expired],
        "suresi_gecmis": len(expired),
    }


@server.tool(
    description=(
        "Başlığında ya da şirket adında verilen metin geçen ilanları arar (en fazla 20). "
        "Kullanıcının adını verdiği bir ilanın id'sini bulmak için kullan."
    )
)
def search_jobs(text: str) -> list[dict]:
    conn = db.connect()
    jobs = db.search_jobs(conn, text)
    conn.close()
    return [short_job(j) for j in jobs]


if __name__ == "__main__":
    server.run()
