import socket
import sqlite3
import threading
import webbrowser
from datetime import date
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

import db
import evaluate
import scan

PAGE = Path(__file__).parent / "web" / "index.html"
JOB_FIELDS = ("id", "source", "title", "company", "job_type", "location", "url",
              "deadline", "first_seen_at", "status", "status_at", "verdict", "reason", "removed_at")
job_lock = threading.Lock()
progress = {"phase": "idle", "done": 0, "total": 0, "error": None, "added": None}


def last_scan(conn):
    row = conn.execute("SELECT MAX(ran_at) AS ran_at FROM scan_runs").fetchone()
    return row["ran_at"]


async def index(request: Request):
    return FileResponse(PAGE)


async def jobs(request: Request):
    conn = db.connect()
    rows = conn.execute("SELECT * FROM jobs ORDER BY first_seen_at DESC").fetchall()
    data = {
        "today": date.today().isoformat(),
        "last_scan": last_scan(conn),
        "runs": db.last_runs(conn),
        "progress": progress,
        "jobs": [{k: row[k] for k in JOB_FIELDS} for row in rows],
    }
    conn.close()
    return JSONResponse(data)


async def set_status(request: Request):
    body = await request.json()
    ids = body.get("ids") or ([body["id"]] if "id" in body else [])
    if not ids:
        return JSONResponse({"error": "İlan seçilmedi."}, status_code=400)
    conn = db.connect()
    try:
        if body.get("status") is None:
            with conn:
                conn.executemany("UPDATE jobs SET status = NULL, status_at = ? WHERE id = ?", [(db.now(), i) for i in ids])
        else:
            db.set_status(conn, ids, body["status"])
    except (ValueError, sqlite3.Error) as error:
        return JSONResponse({"error": str(error)}, status_code=400)
    finally:
        conn.close()
    return JSONResponse({"ok": True})


def set_eval_progress(done, total):
    progress.update(phase="evaluate", done=done, total=total)


def refresh_worker(with_scan):
    try:
        if with_scan:
            progress.update(phase="scan", done=0, total=0)
            results = scan.scan()
            progress["added"] = sum(r["new"] for r in results)
            failed = [r["source"] for r in results if not r["ok"]]
            if failed:
                progress["error"] = "Taranamayan kaynak: " + ", ".join(failed)
        evaluate.evaluate(set_eval_progress)
    except Exception as error:
        progress["error"] = f"{type(error).__name__}: {error}"[:300]
    finally:
        progress["phase"] = "idle"
        job_lock.release()


async def refresh(request: Request):
    body = await request.json()
    if not job_lock.acquire(blocking=False):
        return JSONResponse({"error": "Güncelleme zaten sürüyor."}, status_code=409)
    progress.update(phase="starting", done=0, total=0, error=None, added=None)
    threading.Thread(target=refresh_worker, args=(bool(body.get("scan")),), daemon=True).start()
    return JSONResponse({"ok": True})


app = Starlette(routes=[
    Route("/", index),
    Route("/api/jobs", jobs),
    Route("/api/status", set_status, methods=["POST"]),
    Route("/api/refresh", refresh, methods=["POST"]),
])

HOST, PORT = "127.0.0.1", 8765
URL = f"http://{HOST}:{PORT}"


def already_running():
    with socket.socket() as sock:
        return sock.connect_ex((HOST, PORT)) == 0


if __name__ == "__main__":
    if already_running():
        webbrowser.open(URL)
    else:
        print(f"İlan Takip açık: {URL}  (kapatmak için bu pencereyi kapat)")
        threading.Timer(1.0, webbrowser.open, [URL]).start()
        uvicorn.run(app, host=HOST, port=PORT, log_level="warning")
