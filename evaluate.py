import json
import shutil
import subprocess
from datetime import date
from pathlib import Path

import db

PROFILE_PATH = Path(__file__).parent / "profil.md"
BATCH_SIZE = 20
MODEL = "sonnet"
TIMEOUT_SECONDS = 600
CLAUDE = shutil.which("claude") or "/usr/local/bin/claude"

SCHEMA = {
    "type": "object",
    "properties": {
        "evaluations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "verdict": {"type": "string", "enum": list(db.VERDICTS)},
                    "reason": {"type": "string"},
                },
                "required": ["id", "verdict", "reason"],
            },
        }
    },
    "required": ["evaluations"],
}

INSTRUCTIONS = """Aşağıda bir kullanıcının iş/staj arama profili ve yeni iş ilanları var.
Her ilanın açıklamasının tamamını oku ve profildeki kriterlere göre karar ver:
- "uygun": profile açıkça uyuyor (✅)
- "emin_degil": bazı bilgiler eksik ya da belirsiz, kullanıcının bakması gerekiyor (❓)
- "uygun_degil": profile uymuyor (❌)
Her ilan için Türkçe, tek cümlelik, somut bir gerekçe yaz (ör. hangi şart uyuyor ya da uymuyor).
Profildeki özet formatı kurallarını uygulama, sadece istenen yapıda cevap ver.
Her ilan için tam olarak bir değerlendirme döndür, id'leri değiştirme.

# Profil
{profile}

# İlanlar (JSON)
{jobs}
"""


def pending_jobs(conn):
    today = date.today().isoformat()
    rows = conn.execute(
        """
        SELECT * FROM jobs
        WHERE verdict IS NULL AND status IS NULL AND (deadline IS NULL OR deadline >= ?)
        ORDER BY first_seen_at DESC
        """,
        (today,),
    ).fetchall()
    return [dict(r) for r in rows]


def ask_model(jobs):
    payload = [
        {
            "id": j["id"],
            "baslik": j["title"],
            "sirket": j["company"],
            "tur": j["job_type"],
            "sehir": j["location"],
            "son_basvuru": j["deadline"],
            "aciklama": j["description"] or "",
        }
        for j in jobs
    ]
    prompt = INSTRUCTIONS.format(
        profile=PROFILE_PATH.read_text(encoding="utf-8"),
        jobs=json.dumps(payload, ensure_ascii=False),
    )
    result = subprocess.run(
        [
            CLAUDE, "-p",
            "--output-format", "json",
            "--json-schema", json.dumps(SCHEMA),
            "--model", MODEL,
            "--tools", "",
            "--strict-mcp-config",
            "--no-session-persistence",
        ],
        input=prompt,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_SECONDS,
        cwd=Path(__file__).parent,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip()[:500])
    response = json.loads(result.stdout)
    if response.get("is_error"):
        raise RuntimeError(str(response.get("result"))[:500])
    output = response.get("structured_output") or json.loads(response["result"])
    known = {j["id"] for j in jobs}
    return [e for e in output["evaluations"] if e["id"] in known]


def evaluate(progress=None):
    conn = db.connect()
    jobs = pending_jobs(conn)
    total, done = len(jobs), 0
    if progress:
        progress(done, total)
    for start in range(0, total, BATCH_SIZE):
        batch = jobs[start:start + BATCH_SIZE]
        db.save_evaluations(conn, ask_model(batch))
        done += len(batch)
        if progress:
            progress(done, total)
    conn.close()
    return total


if __name__ == "__main__":
    evaluate(lambda done, total: print(f"{done}/{total}"))
