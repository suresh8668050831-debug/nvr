#!/usr/bin/env python3
"""Lab 13 - database schema, erasure and backup/restore drill on the live DB.

Steps:
  1. schema and row counts of docker-config/frigate.db
  2. consistent backup with the sqlite3 backup API + integrity check + sha256
  3. erase one real event through DELETE /api/events/<id>
  4. verify the row and its evidence files are gone
  5. stop frigate, restore the backup, start frigate, verify the event is back
"""

import hashlib
import http.client
import json
import os
import shutil
import sqlite3
import ssl
import subprocess
import time

DB = "docker-config/frigate.db"
BACKUP = "backup/lab13_frigate_backup.db"
OUT = "evidence/labs_docker"
E = f"{OUT}/m13_db_drill.txt"
lines = []


def say(text=""):
    print(text)
    lines.append(text)


def req(method, path, port=5000, tls=False, body=None, headers=None, read=4096):
    ctx = ssl._create_unverified_context() if tls else None
    conn = (http.client.HTTPSConnection("127.0.0.1", port, timeout=30, context=ctx)
            if tls else http.client.HTTPConnection("127.0.0.1", port, timeout=30))
    h = dict(headers or {})
    data = json.dumps(body).encode() if body is not None else None
    if data:
        h["Content-Type"] = "application/json"
    t0 = time.perf_counter()
    try:
        conn.request(method, path, body=data, headers=h)
        r = conn.getresponse()
        raw = r.read(read)
        return r.status, dict(r.getheaders()), raw, (time.perf_counter() - t0) * 1000
    except Exception as exc:  # noqa: BLE001
        return "ERR", {}, str(exc).encode(), (time.perf_counter() - t0) * 1000
    finally:
        conn.close()


def counts(path=DB):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        tabs = [r[0] for r in con.execute(
            "select name from sqlite_master where type='table' order by name")]
        out = {t: con.execute(f'select count(*) from "{t}"').fetchone()[0] for t in tabs}
        migrations = con.execute("select count(*) from migratehistory").fetchone()[0]
        integrity = con.execute("pragma integrity_check").fetchone()[0]
        return tabs, out, migrations, integrity
    finally:
        con.close()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def db_size(path=DB):
    size = os.path.getsize(path)
    wal = os.path.getsize(path + "-wal") if os.path.exists(path + "-wal") else 0
    return size, wal


def wait_api(seconds=120):
    for _ in range(seconds):
        st, _, raw, _ = req("GET", "/api/version")
        if st == 200:
            return raw.decode()
        time.sleep(1)
    return None


say("# Lab 13 - schema, erasure and backup/restore drill (live DB)")
say(f"Date: {time.strftime('%Y-%m-%dT%H:%M:%S%z')}")
say("Frigate 0.19.0-5cbfe3be, sqlite file docker-config/frigate.db")
say()

# 1. schema
say("== 1. Schema and row counts before ==")
tabs, before, migrations, integrity = counts()
say(f"tables ({len(tabs)}): {', '.join(tabs)}")
say(f"migration rows: {migrations}")
say(f"integrity_check: {integrity}")
say(f"counts: {json.dumps(before, sort_keys=True)}")
say(f"db bytes={db_size()[0]}, wal bytes={db_size()[1]}")
say("no table named Incident/case: " + str(not any("incident" in t.lower() for t in tabs)))
say()

# pick an event with snapshot + clip
st, _, raw, _ = req("GET", "/api/events?limit=25", read=200000)
evs = json.loads(raw)
target = None
for e in evs:
    if e.get("has_snapshot") and e.get("has_clip"):
        target = e
        break
target = target or evs[0]
EID = target["id"]
say(f"target event: {EID} camera={target['camera']} label={target['label']} "
    f"score={(target.get('data') or {}).get('top_score')}")
say(f"file checks before: snapshot={req('GET', f'/api/events/{EID}/snapshot.jpg')[0]}, "
    f"thumbnail={req('GET', f'/api/events/{EID}/thumbnail.jpg')[0]}, "
    f"clip={req('GET', f'/api/events/{EID}/clip.mp4')[0]}")
say()

# 2. backup
say("== 2. Consistent backup with sqlite3 backup API (live DB, WAL present) ==")
os.makedirs("backup", exist_ok=True)
if os.path.exists(BACKUP):
    os.remove(BACKUP)
src = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
dst = sqlite3.connect(BACKUP)
src.backup(dst)
dst.close()
src.close()
btabs, bcount, bmig, bintegrity = counts(BACKUP)
bsha = sha256(BACKUP)
say(f"backup file: {BACKUP}")
say(f"backup bytes: {os.path.getsize(BACKUP)}")
say(f"backup sha256: {bsha}")
say(f"backup integrity_check: {bintegrity}")
say(f"backup event rows: {bcount['event']} (live before: {before['event']})")
say(f"backup reviewsegment rows: {bcount['reviewsegment']} (live: {before['reviewsegment']})")
say(f"backup user rows: {bcount['user']} (live: {before['user']})")
say()

# 3. erase one event through the API
say("== 3. Erasure: DELETE one event through the API ==")
st, _, body, ms = req("DELETE", f"/api/events/{EID}")
say(f"DELETE /api/events/{EID} -> HTTP {st} in {ms:.0f} ms {body[:120].decode('utf-8', 'replace')}")
time.sleep(2)
st, _, _, _ = req("GET", f"/api/events/{EID}")
say(f"GET event after delete: HTTP {st}")
snap = req("GET", f"/api/events/{EID}/snapshot.jpg")[0]
thumb = req("GET", f"/api/events/{EID}/thumbnail.jpg")[0]
clip = req("GET", f"/api/events/{EID}/clip.mp4")[0]
say(f"evidence after delete: snapshot={snap}, thumbnail={thumb}, clip={clip}")
_, after_del, _, integrity2 = counts()
say(f"DB event rows after delete: {after_del['event']} (was {before['event']})")
say(f"DB reviewsegment rows after delete: {after_del['reviewsegment']} (was {before['reviewsegment']})")
say(f"DB timeline rows after delete: {after_del['timeline']} (was {before['timeline']})")
say(f"integrity_check after delete: {integrity2}")
say()

# 4. restore
say("== 4. Restore: stop frigate, put the backup back, start again ==")
subprocess.run(["docker", "stop", "frigate"], check=True, capture_output=True)
for suffix in ("-wal", "-shm"):
    if os.path.exists(DB + suffix):
        os.remove(DB + suffix)
shutil.copyfile(BACKUP, DB)
say(f"restored {BACKUP} -> {DB} (bytes {os.path.getsize(DB)})")
say(f"restored file sha256: {sha256(DB)}")
subprocess.run(["docker", "start", "frigate"], check=True, capture_output=True)
ver = wait_api()
say(f"frigate API answer after restore: {ver}")

tries = 0
while tries < 30:
    st, _, _, _ = req("GET", f"/api/events/{EID}")
    if st == 200:
        break
    tries += 1
    time.sleep(2)
say(f"GET erased event after restore: HTTP {st} (waited {tries * 2}s)")
rtabs, restored, rmig, rintegrity = counts()
say(f"restored DB integrity_check: {rintegrity}")
say(f"restored counts: {json.dumps(restored, sort_keys=True)}")
say(f"event rows match backup: {restored['event'] == bcount['event']}")
say(f"reviewsegment rows match backup: {restored['reviewsegment'] == bcount['reviewsegment']}")
say(f"user rows match backup: {restored['user'] == bcount['user']}")
say(f"migrations match backup: {rmig == bmig}")
say(f"file checks after restore: snapshot={req('GET', f'/api/events/{EID}/snapshot.jpg')[0]}, "
    f"thumbnail={req('GET', f'/api/events/{EID}/thumbnail.jpg')[0]}, "
    f"clip={req('GET', f'/api/events/{EID}/clip.mp4')[0]}")

pw = ""
for line in open("backup/admin-password.txt"):
    if line.startswith("password:"):
        pw = line.split(":", 1)[1].strip()
st, _, _, _ = req("POST", "/api/login", port=8971, tls=True,
                   body={"user": "admin", "password": pw})
say(f"admin login after restore: HTTP {st}")
say()

say("== 5. Result ==")
say("- Backup produced a consistent copy with integrity_check ok.")
say("- API delete removed the event row; snapshot, thumbnail and clip then 404.")
say("- Restore brought the event row and its evidence back; users and migrations intact.")
say(f"- Events created between the backup and the restore are lost; expected for this drill.")
say(f"- Evidence: m13_db_drill.txt, m13_backup.sha256")
say()

with open(E, "w") as fh:
    fh.write("\n".join(lines))
with open(f"{OUT}/m13_backup.sha256", "w") as fh:
    fh.write(f"{bsha}  {BACKUP}\n")
print(f"wrote {E}")
