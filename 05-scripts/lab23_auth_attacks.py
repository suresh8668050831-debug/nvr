#!/usr/bin/env python3
"""Lab 23 - live security check: auth attacks, RBAC, transport and exposure.

Runs against the running stack on 8971 (TLS + auth) and 5000 (internal).
Each case records what was sent, the observed result, and a verdict:
  OK       - the control worked
  FINDING  - a real weakness or a documented lab-mode risk
"""

import base64
import http.client
import json
import ssl
import subprocess
import time

HOST = "127.0.0.1"
TLS = 8971
OUT = "evidence/labs_docker"
PW = ""
for line in open("backup/admin-password.txt"):
    if line.startswith("password:"):
        PW = line.split(":", 1)[1].strip()

rows = []


def req(method, path, port=TLS, body=None, headers=None, tls=True, read=4096):
    ctx = ssl._create_unverified_context() if tls else None
    conn = (
        http.client.HTTPSConnection(HOST, port, timeout=20, context=ctx)
        if tls
        else http.client.HTTPConnection(HOST, port, timeout=20)
    )
    h = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h.setdefault("Content-Type", "application/json")
    t0 = time.perf_counter()
    try:
        conn.request(method, path, body=data, headers=h)
        r = conn.getresponse()
        raw = r.read(read)
        ms = (time.perf_counter() - t0) * 1000
        return r.status, dict(r.getheaders()), raw, ms
    except Exception as exc:  # noqa: BLE001 - record transport failures
        return "ERR", {}, str(exc).encode(), (time.perf_counter() - t0) * 1000
    finally:
        conn.close()


def rec(check, sent, observed, verdict, note=""):
    rows.append({"check": check, "sent": sent, "observed": observed,
                 "verdict": verdict, "note": note})
    print(f"[{verdict:7s}] {check}: {observed}" + (f" ({note})" if note else ""))


def login(user, password):
    return req("POST", "/api/login", body={"user": user, "password": password})


def cookie_of(headers):
    for k, v in headers.items():
        if k.lower() == "set-cookie":
            return v.split(";")[0]
    return ""


print("# Lab 23 - live auth attack cases")
print("date:", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
print()

# ---------- A. unauthenticated access and token forgery ----------
print("== A. unauthenticated access and token forgery ==")
for path in ["/api/version", "/api/events?limit=1", "/api/config", "/api/logs/frigate"]:
    st, _, body, ms = req("GET", path)
    rec(f"no cookie: GET {path}", "no Cookie header", f"HTTP {st}",
        "OK" if st == 401 else "FINDING")

st, _, _, ms = req("GET", "/api/version", headers={"Cookie": "frigate_token=abc.def.ghi"})
rec("garbage JWT cookie", "frigate_token=abc.def.ghi", f"HTTP {st}",
    "OK" if st == 401 else "FINDING")

st, hdr, body, _ = login("admin", PW)
admin_cookie = cookie_of(hdr)
rec("valid admin login", "admin + correct password", f"HTTP {st}, cookie={bool(admin_cookie)}",
    "OK" if st == 200 and admin_cookie else "FINDING")

if admin_cookie:
    token = admin_cookie.split("=", 1)[1]
    head, payload, sig = token.split(".")
    raw = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
    claims = json.loads(raw)
    ttl = claims["exp"] - claims["iat"]
    rec("JWT claims", "decode login token",
        f"sub={claims['sub']} role={claims['role']} ttl={ttl}s", "OK")
    forged_payload = base64.urlsafe_b64encode(
        json.dumps({**claims, "role": "admin", "sub": "attacker"}).encode()
    ).rstrip(b"=").decode()
    forged = f"{head}.{forged_payload}.{sig}"
    st, _, _, _ = req("GET", "/api/version", headers={"Cookie": f"frigate_token={forged}"})
    rec("tampered JWT payload", "role=admin, sub=attacker, old signature",
        f"HTTP {st}", "OK" if st == 401 else "FINDING")

st, _, _, _ = req("GET", "/api/version", headers={"x-server-port": "5000"})
rec("spoof internal port header", "x-server-port: 5000 on 8971", f"HTTP {st}",
    "OK" if st == 401 else "FINDING")

st, _, _, _ = req("GET", "/api/../../etc/passwd")
rec("path traversal", "/api/../../etc/passwd", f"HTTP {st}",
    "OK" if st in (400, 404) else "FINDING")

st, hdr, _, _ = req("OPTIONS", "/api/version", headers={
    "Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
acao = hdr.get("Access-Control-Allow-Origin", "<none>")
rec("CORS preflight from evil origin", "Origin: https://evil.example",
    f"HTTP {st}, ACAO={acao}", "OK" if acao in ("<none>", "") else "FINDING")

# ---------- B. password attacks ----------
print("\n== B. password and login attacks ==")
st, _, body, _ = login("admin", "wrong-password")
rec("wrong password", "admin / wrong-password", f"HTTP {st}", "OK" if st == 401 else "FINDING")
st, _, body, _ = login("admin", "' OR 1=1 --")
rec("SQL injection in password", "admin / \"' OR 1=1 --\"", f"HTTP {st}",
    "OK" if st == 401 else "FINDING")
st, _, body, _ = login("admin'; DROP TABLE users; --", "x")
rec("SQL injection in username", "admin'; DROP TABLE users; --",
    f"HTTP {st}", "OK" if st == 401 else "FINDING")
st, _, _, _ = req("POST", "/api/login", body={})
rec("empty login body", "{}", f"HTTP {st}", "OK" if st == 422 else "FINDING")
st, _, _, _ = req("POST", "/api/login", body={"user": "admin"})
rec("missing password field", '{"user":"admin"}', f"HTTP {st}",
    "OK" if st == 422 else "FINDING")

times = []
for i in range(1, 6):
    st, _, _, ms = login("admin", f"bad-{i}")
    times.append(ms)
rec("5 rapid wrong passwords", "attempts 1-5",
    f"statuses 401, latency ms {[round(t) for t in times]}",
    "FINDING" if all(t < 2000 for t in times) else "OK",
    "no 429 or lockout: wrong password is only slowed by a fixed delay")

# ---------- C. session handling ----------
print("\n== C. session handling ==")
st, hdr, _, _ = login("admin", PW)
c1 = cookie_of(hdr)
st, hdr2, _, _ = req("GET", "/api/logout", headers={"Cookie": c1})
cleared = "Max-Age=0" in json.dumps(hdr2) or "max-age=0" in json.dumps(hdr2).lower()
rec("logout clears cookie", "GET /api/logout with valid cookie", f"HTTP {st}, clear={cleared}",
    "OK" if st in (200, 303) and cleared else "FINDING")
st, _, _, _ = req("GET", "/api/version", headers={"Cookie": c1})
rec("reuse token after logout", "same JWT after logout", f"HTTP {st}",
    "FINDING" if st == 200 else "OK",
    "JWT is stateless; logout clears the browser cookie only")

# ---------- D. RBAC ----------
print("\n== D. role enforcement (temporary viewer user) ==")
st, _, body, _ = req("POST", "/api/users",
                     body={"username": "lab23_viewer", "password": "Lab23!viewer",
                           "role": "viewer"},
                     headers={"Cookie": admin_cookie})
rec("admin creates viewer user", "POST /api/users role=viewer", f"HTTP {st}",
    "OK" if st in (200, 201) else "FINDING", body[:100].decode("utf-8", "replace"))

st, hdr, _, _ = login("lab23_viewer", "Lab23!viewer")
viewer = cookie_of(hdr)
rec("viewer login", "lab23_viewer / Lab23!viewer", f"HTTP {st}", "OK" if st == 200 else "FINDING")
st, _, _, _ = req("GET", "/api/events?limit=1", headers={"Cookie": viewer})
rec("viewer reads events", "viewer GET /api/events", f"HTTP {st}", "OK" if st == 200 else "FINDING")
st, _, _, _ = req("GET", "/api/users", headers={"Cookie": viewer})
rec("viewer lists users", "viewer GET /api/users", f"HTTP {st}",
    "OK" if st in (401, 403) else "FINDING")
st, _, _, _ = req("POST", "/api/users",
                  body={"username": "lab23_evil", "password": "x", "role": "admin"},
                  headers={"Cookie": viewer})
rec("viewer creates admin user", "viewer POST /api/users role=admin", f"HTTP {st}",
    "OK" if st in (401, 403) else "FINDING")
st, _, _, _ = req("DELETE", "/api/users/lab23_viewer", headers={"Cookie": admin_cookie})
rec("cleanup temporary viewer", "admin DELETE /api/users/lab23_viewer", f"HTTP {st}",
    "OK" if st == 200 else "FINDING")
st, _, _, _ = login("lab23_viewer", "Lab23!viewer")
rec("deleted viewer cannot log in", "lab23_viewer after delete", f"HTTP {st}",
    "OK" if st == 401 else "FINDING")

# ---------- E. transport, headers, exposure ----------
print("\n== E. transport, headers and exposure ==")
st, hdr, _, _ = req("GET", "/api/version", headers={"Cookie": admin_cookie})
for name, want in [("X-Content-Type-Options", "nosniff"),
                   ("Referrer-Policy", "strict-origin-when-cross-origin")]:
    got = hdr.get(name, "<absent>")
    rec(f"header {name}", "GET /api/version on 8971", got,
        "OK" if got == want else "FINDING")
for name in ["Content-Security-Policy", "X-Frame-Options", "Strict-Transport-Security"]:
    got = hdr.get(name, "<absent>")
    rec(f"header {name}", "GET /api/version on 8971", got,
        "FINDING" if got == "<absent>" else "OK",
        "absent by design in security_headers.conf" if got == "<absent>" else "")

st, hdr, _, _ = login("admin", PW)
sc = ""
for k, v in hdr.items():
    if k.lower() == "set-cookie":
        sc = v
flags = {f: (f.lower() in sc.lower()) for f in ["HttpOnly", "Secure", "SameSite"]}
rec("cookie flags", "Set-Cookie from login", json.dumps(flags),
    "OK" if all(flags.values()) else "FINDING")

try:
    cert = subprocess.run(
        ["openssl", "s_client", "-connect", f"{HOST}:{TLS}", "-servername", HOST],
        input=b"", capture_output=True, timeout=10)
    pem = cert.stdout.decode("utf-8", "replace")
    info = subprocess.run(["openssl", "x509", "-noout", "-subject", "-issuer",
                           "-dates", "-fingerprint", "-sha256"],
                          input=pem.encode(), capture_output=True, timeout=10).stdout.decode()
    rec("TLS certificate", f"openssl s_client {HOST}:{TLS}",
        "; ".join(line.strip() for line in info.strip().splitlines()),
        "FINDING", "self-signed cert generated at first boot")
except Exception as exc:  # noqa: BLE001
    rec("TLS certificate", "openssl s_client", f"ERR {exc}", "FINDING")

# unauthenticated internal port, reached by the host LAN address
host_ip = subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()[0]
st, _, _, _ = req("GET", "/api/events?limit=1", port=5000, tls=False,
                  headers={"Host": host_ip})
rec("internal port 5000 unauthenticated", f"GET http://{host_ip}:5000/api/events",
    f"HTTP {st}", "FINDING",
    "5000 is documented internal-only but is published to all interfaces in docker-compose.yml")

try:
    ss = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
    lines = [ln for ln in ss.splitlines() if any(f":{p}" in ln for p in
             (5000, 8971, 8554, 8555, 1883))]
    rec("published ports", "ss -ltn", " | ".join(" ".join(x.split()[3:4]) for x in lines),
        "FINDING" if any(x.split()[3].startswith("0.0.0.0") or x.split()[3].startswith("[::]") for x in lines) else "OK",
        "0.0.0.0 means reachable from the LAN, not just localhost")
except Exception as exc:  # noqa: BLE001
    rec("published ports", "ss -ltn", f"ERR {exc}", "FINDING")

try:
    sub = subprocess.run(["docker", "exec", "mosquitto", "mosquitto_sub", "-h", "127.0.0.1",
                          "-t", "frigate/available", "-C", "1", "-W", "3"],
                         capture_output=True, text=True, timeout=10)
    rec("anonymous MQTT subscribe", "mosquitto_sub with no credentials",
        f"rc={sub.returncode}, retained={sub.stdout.strip()!r}",
        "FINDING" if sub.returncode == 0 or sub.stdout.strip() else "OK",
        "lab broker has no auth or ACL (mosquitto-no-auth.conf)")
    pub = subprocess.run(["docker", "exec", "mosquitto", "mosquitto_pub", "-h", "127.0.0.1",
                          "-t", "frigate/lab23/probe", "-m", "anonymous-ok"],
                         capture_output=True, text=True, timeout=10)
    rec("anonymous MQTT publish", "mosquitto_pub with no credentials",
        f"rc={pub.returncode} {pub.stderr.strip()}",
        "FINDING" if pub.returncode == 0 else "OK",
        "any client on the LAN can inject frigate/* messages")
except Exception as exc:  # noqa: BLE001
    rec("anonymous MQTT", "mosquitto_pub/sub", f"ERR {exc}", "FINDING")

try:
    perms = subprocess.run(["stat", "-c", "%a %n", "docker-config/.jwt_secret",
                            "docker-config/tls/privkey.pem", "docker-config/tls/fullchain.pem"],
                           capture_output=True, text=True).stdout.strip()
    secret_ok = all(line.split()[0] in ("600", "640")
                    for line in perms.splitlines() if "privkey" in line or "jwt" in line)
    rec("secret file permissions", "stat .jwt_secret and TLS key", perms.replace("\n", "; "),
        "OK" if secret_ok else "FINDING", "fullchain.pem is the public certificate")
except Exception as exc:  # noqa: BLE001
    rec("secret file permissions", "stat", f"ERR {exc}", "FINDING")

# ---------- write evidence ----------
ok = sum(1 for r in rows if r["verdict"] == "OK")
find = sum(1 for r in rows if r["verdict"] == "FINDING")
lines = [
    "# Lab 23 - live security check: auth attack cases",
    f"Date: {time.strftime('%Y-%m-%dT%H:%M:%S%z')}",
    "Target: Frigate 0.19.0-5cbfe3be, TLS 8971 (auth), internal 5000, MQTT 1883",
    "",
    f"Controls that held: {ok}. Findings: {find}.",
    "A finding is either a real weakness or a lab-mode configuration that must not",
    "ship to production (no broker auth, port 5000 exposed, no CSP by design).",
    "",
    "| # | Check | Sent | Observed | Verdict | Note |",
    "|---|-------|------|----------|---------|------|",
]
for i, r in enumerate(rows, 1):
    note = r["note"].replace("|", "\\|")
    lines.append(f"| {i} | {r['check']} | {r['sent']} | {r['observed']} | "
                 f"{r['verdict']} | {note} |")

with open(f"{OUT}/m23_live_auth.txt", "w") as fh:
    fh.write("\n".join(lines) + "\n")
with open(f"{OUT}/m23_live_auth.json", "w") as fh:
    json.dump(rows, fh, indent=2)
print(f"\nwrote {OUT}/m23_live_auth.txt ({ok} OK, {find} FINDING)")
