import db
from sources import akbank, atos, coderspace, flowq, isbank, kariyernet, lever, roketsan, sahibinden, savunma_kariyer, turkcell, youthall, youthall_events

SOURCES = [savunma_kariyer, coderspace, youthall, lever, isbank, flowq, kariyernet, roketsan, atos, akbank, sahibinden, youthall_events, turkcell]


def scan():
    conn = db.connect()
    results = []
    for source in SOURCES:
        try:
            jobs = source.fetch_jobs()
        except Exception as error:
            db.log_run(conn, source.SOURCE, ok=False, error=f"{type(error).__name__}: {error}")
            print(f"{source.SOURCE}: HATA - {error}")
            results.append({"source": source.SOURCE, "ok": False, "found": 0, "new": 0})
            continue

        new = db.save_jobs(conn, source.SOURCE, jobs)
        if jobs and not getattr(source, "PARTIAL_LIST", False):
            db.mark_removed(conn, source.SOURCE, [job["external_id"] for job in jobs])
        db.log_run(conn, source.SOURCE, ok=True, found=len(jobs), new=new)
        may_be_empty = getattr(source, "MAY_BE_EMPTY", False)
        warning = "  (UYARI: hiç ilan gelmedi, ayrıştırıcı bozulmuş olabilir)" if not jobs and not may_be_empty else ""
        print(f"{source.SOURCE}: {len(jobs)} ilan bulundu, {new} yeni{warning}")
        results.append({"source": source.SOURCE, "ok": True, "found": len(jobs), "new": new})
    conn.close()
    return results


if __name__ == "__main__":
    scan()
