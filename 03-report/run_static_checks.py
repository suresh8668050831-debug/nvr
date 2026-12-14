#!/usr/bin/env python3
"""VisionGuard handbook - static (source/video) lab checks.
Runs each check and records PASS/FAIL with the real command output.
"""
import json, os, re, subprocess, sys, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(ROOT, "src", "frigate")
EVID = os.path.join(ROOT, "evidence")
BIN = os.path.join(ROOT, "bin")
os.makedirs(EVID, exist_ok=True)
results = []


def sh(cmd, cwd=REPO):
    p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def check(lab, kind, desc, cmd, predicate):
    rc, out = sh(cmd)
    try:
        ok = bool(predicate(out, rc))
    except Exception as e:  # predicate error == fail
        ok = False
        out += f"\n[PREDICATE ERROR] {e}"
    results.append({"lab": lab, "kind": kind, "desc": desc, "cmd": cmd,
                    "rc": rc, "pass": ok, "out": out[:1500]})
    print(f"[{'PASS' if ok else 'FAIL'}] {lab} {kind}: {desc}")
    return out


def has(s):
    return lambda out, rc: s in out


def no(s):
    return lambda out, rc: s not in out


# ---------------- LAB 02 ----------------
check("LAB02", "pos", "commit is 5cbfe3be",
      "git rev-parse --short HEAD", has("5cbfe3be"))
check("LAB02", "pos", "LICENSE is MIT",
      "head -4 LICENSE", has("MIT License"))
check("LAB02", "pos", "14 detector backends",
      "ls frigate/detectors/plugins/ | grep -v __init__ | wc -l",
      lambda o, r: o.strip() == "14")
check("LAB02", "pos", "comms has mqtt/ws/webpush/dispatcher",
      "ls frigate/comms/", lambda o, r: all(x in o for x in
      ["mqtt.py", "ws.py", "webpush.py", "dispatcher.py"]))
check("LAB02", "pos", "authenticated port 8971 documented",
      "grep -c 8971 docs/docs/frigate/installation.md",
      lambda o, r: int(o.strip()) >= 3)
check("LAB02", "pos", "web UI is React/TS entry",
      "ls web/src/App.tsx", has("App.tsx"))
# Lab 02 states VERSION lives in pyproject.toml. Verify the claim.
check("LAB02", "neg", "handbook command grep VERSION pyproject.toml should hit",
      "grep -n '^VERSION' pyproject.toml", lambda o, r: r == 0)
check("LAB02", "neg", "port 8978 must not exist in repo",
      "grep -rq 8978 docs frigate config", lambda o, r: r != 0)

# ---------------- LAB 03 ----------------
check("LAB03", "pos", "required_zones exists for snapshots",
      "grep -rn required_zones frigate/config/camera/snapshots.py | head -2",
      has("required_zones"))
check("LAB03", "pos", "pre_capture/post_capture in recording config",
      "grep -n 'pre_capture\\|post_capture' frigate/config/camera/record.py | head -4",
      lambda o, r: "pre_capture" in o and "post_capture" in o)
check("LAB03", "pos", "review package exists",
      "ls frigate/review/ | head", has("maintainer.py"))
check("LAB03", "neg", "requirement anchor that does not exist must fail",
      "grep -rq 'guard_case_management' frigate/", lambda o, r: r != 0)

# ---------------- LAB 04 ----------------
check("LAB04", "pos", "worker start_* inventory present",
      "grep -c 'def start_' frigate/app.py", lambda o, r: int(o.strip()) > 0)
check("LAB04", "neg", "handbook says exactly 12 start_* methods",
      "grep -c 'def start_' frigate/app.py", lambda o, r: o.strip() == "12")
check("LAB04", "pos", "workers spawned as OS processes",
      "grep -c 'multiprocessing\\|Process(' frigate/app.py",
      lambda o, r: int(o.strip()) > 0)
check("LAB04", "pos", "shared memory frame bus",
      "grep -rl shm frigate/video/ | head -3", has("ffmpeg.py"))
check("LAB04", "pos", "single publish primitive",
      "grep -n 'def publish' frigate/comms/base_communicator.py", has("def publish"))

# ---------------- LAB 05 ----------------
check("LAB05", "pos", "FrigateApp class location",
      "grep -ln 'class FrigateApp' frigate/app.py", has("frigate/app.py"))
check("LAB05", "pos", "webpush/vapid present",
      "grep -rln 'webpush\\|vapid' frigate/ | head -4",
      lambda o, r: "webpush.py" in o)
check("LAB05", "pos", "nginx security headers are active add_header lines",
      "grep '^add_header' docker/main/rootfs/usr/local/nginx/conf/security_headers.conf",
      lambda o, r: "X-Content-Type-Options" in o and "Referrer-Policy" in o)
check("LAB05", "neg", "nginx hardening includes active CSP/frame headers (handbook implies hardening)",
      "grep '^add_header.*Content-Security-Policy\\|^add_header.*X-Frame-Options' docker/main/rootfs/usr/local/nginx/conf/security_headers.conf",
      lambda o, r: r == 0)
check("LAB05", "neg", "handbook says ~35 frigate packages; this commit differs",
      "ls frigate/ | wc -l", lambda o, r: o.strip() == "35")

# ---------------- LAB 09 (source half) ----------------
check("LAB09", "pos", "detect.fps is configurable",
      "grep -n 'fps: int' frigate/config/camera/detect.py", has("fps: int"))
check("LAB09", "pos", "max_disappeared config present",
      "grep -n 'max_disappeared' frigate/config/camera/detect.py", has("max_disappeared"))
check("LAB09", "neg", "no runtime stats without a running Frigate",
      "python3 -c \"import urllib.request;urllib.request.urlopen('http://localhost:5000/api/stats',timeout=2)\"",
      lambda o, r: r != 0)

# ---------------- LAB 13 ----------------
check("LAB13", "pos", "models.py defines Event table with zones",
      "grep -n 'class Event\\|zones =' frigate/models.py | head -3",
      lambda o, r: "class Event" in o and "zones" in o)
check("LAB13", "pos", "14 model classes == 14 tables",
      "grep -c '^class .*(Model)' frigate/models.py", lambda o, r: o.strip() == "14")
check("LAB13", "pos", "migrations present",
      "ls migrations/*.py | wc -l", lambda o, r: int(o.strip()) > 10)
check("LAB13", "neg", "table that models.py does not define",
      "grep -c 'class Incident' frigate/models.py", lambda o, r: o.strip() == "0")

# ---------------- LAB 14 (static routes) ----------------
check("LAB14", "pos", "/api/stats route registered",
      "grep -n 'router.get(\"/stats\"' frigate/api/app.py", has('get("/stats"'))
check("LAB14", "pos", "/api/events route registered",
      "grep -rn 'api/events' frigate/api/defs/*.py frigate/api/*.py | head -2", has("events"))
check("LAB14", "pos", "export API module exists",
      "ls frigate/api/export.py", has("export.py"))
check("LAB14", "neg", "8971 must require auth (auth deps exist)",
      "grep -c 'require_role\\|allow_any_authenticated' frigate/api/auth.py",
      lambda o, r: int(o.strip()) > 0)

# ---------------- LAB 16 ----------------
check("LAB16", "pos", "Review type defined",
      "grep -n 'interface Review' web/src/types/review.ts", has("interface Review"))
check("LAB16", "pos", "review view files exist",
      "grep -rln -i review web/src/views | head -5", lambda o, r: len(o.strip()) > 0)
check("LAB16", "pos", "views call API hooks",
      "grep -rln 'useApi\\|fetch(' web/src/views | head -3", lambda o, r: len(o.strip()) > 0)
check("LAB16", "neg", "invented file web/src/views/Review.tsx must not exist",
      "ls web/src/views/Review.tsx", lambda o, r: r != 0)

# ---------------- LAB 18 ----------------
check("LAB18", "pos", "detector contract exists",
      "sed -n '1,80p' frigate/object_detection/base.py | grep -n 'class \\|def detect_raw' | head -5",
      has("class"))
check("LAB18", "pos", "genai plugin list",
      "ls frigate/genai/plugins/", lambda o, r: "ollama.py" in o and "openai.py" in o)
check("LAB18", "pos", "third-party extension doc exists",
      "ls docs/docs/integrations/third_party_extensions.md", has("third_party_extensions.md"))
check("LAB18", "neg", "no unofficial SMS plugin in genai plugins",
      "ls frigate/genai/plugins/", no("sms"))

# ---------------- LAB 23 (static security) ----------------
check("LAB23", "pos", "nginx sets nosniff + referrer policy",
      "grep '^add_header' docker/main/rootfs/usr/local/nginx/conf/security_headers.conf",
      lambda o, r: "X-Content-Type-Options" in o and "Referrer-Policy" in o)
check("LAB23", "neg", "no active CSP header (documented as deliberate)",
      "grep '^add_header.*Content-Security-Policy' docker/main/rootfs/usr/local/nginx/conf/security_headers.conf",
      lambda o, r: r != 0)
check("LAB23", "neg", "example config has no real password value",
      "grep -c 'password:' config/config.yml.example", lambda o, r: o.strip() == "0")
check("LAB23", "neg", "no committed private key material",
      "grep -rl 'BEGIN RSA PRIVATE KEY\\|BEGIN OPENSSH PRIVATE KEY' config/ docs/ | head -3",
      lambda o, r: o.strip() == "")

# ---------------- LAB 20 (static compose/config) ----------------
check("LAB20", "pos", "compose defines mqtt broker service",
      "grep -n 'mqtt:' docker-compose.yml | head -2", has("mqtt:"))
check("LAB20", "pos", "install docs publish 8971, 8554, 8555",
      "grep -n '8971\\|8554\\|8555' docs/docs/frigate/installation.md | head -8",
      lambda o, r: all(x in o for x in ["8971", "8554", "8555"]))
check("LAB20", "pos", "config example has cameras + mqtt",
      "grep -n '^cameras:\\|^mqtt:' config/config.yml.example",
      lambda o, r: all(x in o for x in ["cameras:", "mqtt:"]))
check("LAB20", "pos", "main Dockerfile exists for image build",
      "ls docker/main/Dockerfile", has("Dockerfile"))
check("LAB20", "neg", "docker binary is absent on this host",
      "command -v docker", lambda o, r: r != 0)

json.dump(results, open(os.path.join(EVID, "static_results.json"), "w"), indent=2)
with open(os.path.join(EVID, "static_results.txt"), "w") as f:
    for r in results:
        f.write(f"[{'PASS' if r['pass'] else 'FAIL'}] {r['lab']} {r['kind']}: {r['desc']}\n")
        f.write(f"  $ {r['cmd']}\n  rc={r['rc']}\n")
        f.write("  " + r["out"].strip().replace("\n", "\n  ")[:800] + "\n\n")
p = sum(1 for r in results if r["pass"])
print(f"\n{p}/{len(results)} checks passed")
sys.exit(0 if p == len(results) else 1)
