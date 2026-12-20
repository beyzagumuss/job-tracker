import email
import imaplib
import re
import subprocess
from urllib.parse import unquote

from sources.common import html_to_text

SOURCE = "kariyernet"
MAY_BE_EMPTY = True
PARTIAL_LIST = True
KEYCHAIN_SERVICE = "ilan-takip-gmail"
IMAP_HOST = "imap.gmail.com"
LOOKBACK_DAYS = 21
SEARCH = f"from:kariyer.net newer_than:{LOOKBACK_DAYS}d"
JOB_ID = re.compile(r"kariyer\.net/is-ilani/[^\s\"'<>&?]*?-(\d{5,})")
APPLY_LINE = re.compile(r"^(hemen\s+)?başvur$", re.I)
JOB_URL = "https://www.kariyer.net/is-ilani/a-a-{id}"


def credentials():
    try:
        info = subprocess.run(
            ["security", "find-generic-password", "-s", KEYCHAIN_SERVICE],
            capture_output=True, text=True, check=True,
        ).stdout
        password = subprocess.run(
            ["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"],
            capture_output=True, text=True, check=True,
        ).stdout.replace(" ", "").strip()
    except subprocess.CalledProcessError:
        raise RuntimeError("Gmail uygulama şifresi Anahtar Zinciri'nde bulunamadı") from None
    account = re.search(r'"acct"<blob>="([^"]+)"', info)
    if not account:
        raise RuntimeError("Anahtar Zinciri kaydında Gmail adresi yok")
    return account.group(1), password


def all_mail_folder(conn):
    _, folders = conn.list()
    for raw in folders:
        line = raw.decode()
        if "\\All" in line:
            return line.rsplit(' "/" ', 1)[-1]
    return "INBOX"


def message_html(message):
    for part in message.walk():
        if part.get_content_type() == "text/html":
            return part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")
    for part in message.walk():
        if part.get_content_type() == "text/plain":
            return part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")
    return ""


def parse_jobs(raw_html):
    ids = list(dict.fromkeys(JOB_ID.findall(unquote(unquote(raw_html)))))
    lines = [line.strip() for line in html_to_text(raw_html).splitlines() if line.strip()]
    blocks = []
    for index, line in enumerate(lines):
        if APPLY_LINE.match(line) and index >= 2 and not APPLY_LINE.match(lines[index - 1]):
            blocks.append((lines[index - 2], lines[index - 1]))
    return [
        {
            "external_id": job_id,
            "title": title,
            "company": company,
            "job_type": None,
            "location": None,
            "url": JOB_URL.format(id=job_id),
            "deadline": None,
            "description": "Kariyer.net e-posta bildirimi. Mailde sadece başlık ve şirket var, açıklama ilan sayfasında.",
        }
        for job_id, (title, company) in zip(ids, blocks)
    ]


def fetch_jobs():
    user, password = credentials()
    conn = imaplib.IMAP4_SSL(IMAP_HOST)
    try:
        conn.login(user, password)
        conn.select(all_mail_folder(conn), readonly=True)
        _, data = conn.search(None, "X-GM-RAW", f'"{SEARCH}"')
        jobs = {}
        for number in data[0].split():
            _, parts = conn.fetch(number, "(BODY.PEEK[])")
            message = email.message_from_bytes(parts[0][1])
            for job in parse_jobs(message_html(message)):
                jobs.setdefault(job["external_id"], job)
        return list(jobs.values())
    finally:
        try:
            conn.logout()
        except Exception:
            pass


if __name__ == "__main__":
    for job in fetch_jobs():
        print(f"{job['external_id']}  {job['company'][:30]:<30}  {job['title'][:60]}")
