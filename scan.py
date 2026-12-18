import db
from sources import coderspace, flowq, isbank, lever, savunma_kariyer, youthall

SOURCES = [savunma_kariyer, coderspace, youthall, lever, isbank, flowq]


def scan():
    conn = db.connect()
    for source in SOURCES:
        try:
            jobs = source.fetch_jobs()
        except Exception as error:
            db.log_run(conn, source.SOURCE, ok=False, error=f"{type(error).__name__}: {error}")
            print(f"{source.SOURCE}: HATA - {error}")
            continue

        new = db.save_jobs(conn, source.SOURCE, jobs)
        db.log_run(conn, source.SOURCE, ok=True, found=len(jobs), new=new)
        may_be_empty = getattr(source, "MAY_BE_EMPTY", False)
        warning = "  (UYARI: hiç ilan gelmedi, ayrıştırıcı bozulmuş olabilir)" if not jobs and not may_be_empty else ""
        print(f"{source.SOURCE}: {len(jobs)} ilan bulundu, {new} yeni{warning}")
    conn.close()


if __name__ == "__main__":
    scan()
