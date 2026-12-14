#!/usr/bin/env python3
"""Build a beginner PDF guide for the VisionGuard / Frigate lab (modules 1-26).

Content comes from REPORT.md, SETUP.md and evidence/INDEX.md. No new tests run.
Output: VisionGuard_Modules_1-26_Beginners_Guide.pdf in the project root.
"""
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.pdfgen import canvas

OUT = "VisionGuard_Modules_1-26_Beginners_Guide.pdf"

ACCENT = colors.HexColor("#1f4e79")
LIGHT = colors.HexColor("#eef3f8")
GREY = colors.HexColor("#555555")

ss = getSampleStyleSheet()
S = {
    "title": ParagraphStyle("title", parent=ss["Title"], fontSize=26, leading=32,
                            textColor=ACCENT, spaceAfter=6),
    "sub": ParagraphStyle("sub", parent=ss["Normal"], fontSize=13, leading=19,
                          textColor=GREY, alignment=1),
    "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontSize=17, leading=21,
                         textColor=ACCENT, spaceBefore=10, spaceAfter=6),
    "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12.5, leading=16,
                         textColor=ACCENT, spaceBefore=8, spaceAfter=3),
    "body": ParagraphStyle("body", parent=ss["Normal"], fontSize=10, leading=14.5,
                           alignment=TA_JUSTIFY, spaceAfter=4),
    "small": ParagraphStyle("small", parent=ss["Normal"], fontSize=8.5, leading=11.5,
                            textColor=GREY, spaceAfter=2),
    "bullet": ParagraphStyle("bullet", parent=ss["Normal"], fontSize=10, leading=14,
                             leftIndent=12, bulletIndent=2, spaceAfter=2),
    "cell": ParagraphStyle("cell", parent=ss["Normal"], fontSize=8.5, leading=11),
}


def footer(cv: canvas.Canvas, doc):
    cv.saveState()
    cv.setFont("Helvetica", 8)
    cv.setFillColor(GREY)
    cv.drawString(20 * mm, 12 * mm, "VisionGuard handbook - hands-on guide for beginners")
    cv.drawRightString(190 * mm, 12 * mm, "Page %d" % doc.page)
    cv.setStrokeColor(LIGHT)
    cv.line(20 * mm, 15 * mm, 190 * mm, 15 * mm)
    cv.restoreState()


def P(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="\u2022") for t in items]


# ---------------------------------------------------------------- content ----
# Each module: (number, title, plain purpose, what was run, result, why it matters,
#               evidence path)
MODULES = [
    ("01", "Inspect a real video file",
     "A camera video is just a file with a codec, a size and a frame rate. This module learns to read those values with <b>ffprobe</b> before Frigate ever sees the video.",
     "Probed three local clips (720p h264, 360p h264, HEVC 720p). Also tried a missing file, a fake .mp4 full of random bytes, and a wrong-width check.",
     "720p: h264, 1280x720, 25/1 frames per second, 78,707 bps. 360p: 42,443 bps. HEVC 720p: 53,217 bps. All three negative cases failed as expected (exit code 1, <i>moov atom not found</i>, width 640).",
     "You can trust a file only after you measure it. Bad input is caught early, before it reaches the detector.",
     "evidence/m01_probe_720p.txt, evidence/m01_negative.txt"),
    ("02", "Capability map",
     "Read the source tree and list what the product can really do: detector backends, message queue, web UI, licence.",
     "Counted detector backends and packages, looked for communication files, the HTTPS port 8971 and the React folder web/src.",
     "14 detector backends found, MIT licence, React UI present, port 8971 documented. Port 8978 does not exist.",
     "A feature list from the vendor must be checked in the code. Two claims in the handbook were wrong (see Drift below).",
     "evidence/m02_capability_evidence.txt"),
    ("03", "Requirement matrix",
     "Turn customer needs into a table of requirements, each tied to a real place in the code.",
     "Built 8 requirement rows and searched the source for each anchor. Added one invented anchor as a control.",
     "All 8 real anchors were found. The invented anchor guard_case_management had 0 hits.",
     "A requirement table is only useful when every row points at real evidence.",
     "evidence/m03_requirement_matrix.md"),
    ("04", "Worker map",
     "Frigate runs many worker processes. This module maps which worker does what.",
     "Searched for start_* worker methods and the shared memory bus.",
     "14 start_* methods found, multiprocessing and a shared-memory bus, one publish function. The handbook says 12.",
     "You need the worker map to know where a problem comes from: capture, detect, record or output.",
     "evidence/static_results.txt"),
    ("05", "Orientation pass",
     "A first walk through the app entry point, the web push path and the nginx web server.",
     "Read FrigateApp, the webpush code, the nginx config and the package list.",
     "Entry point, webpush and 8971 confirmed. 40 packages in frigate/ (handbook says about 35). nginx sets only X-Content-Type-Options and Referrer-Policy, not CSP or X-Frame-Options.",
     "The word hardening in the handbook is too strong. The code shows what is real.",
     "evidence/static_results.json"),
    ("06", "Lifecycle observation",
     "Watch the running system: which processes exist, and what changes when you restart one.",
     "Listed all processes in the container with ps, then restarted the detector.",
     "40 processes: nginx master and 4 workers, go2rtc, 2 ffmpeg per camera, frigate.detector:cpu, recording_manager, review_segment_manager, embeddings_manager, output and audio_manager, plus process: and capture: per camera. The detector PID changed from 890 to 898 after restart.",
     "A process list is the fastest health check. Restart behaviour shows what recovers on its own.",
     "evidence/labs_docker/m06_lifecycle_ps.txt"),
    ("07", "Synthetic RTSP camera and go2rtc restream",
     "Real cameras were not available, so a fake RTSP camera was built from a file, then re-streamed through go2rtc.",
     "Started go2rtc 1.10.0 as a small service (API 1984, RTSP 8556), published the clip, decoded 100 frames, restarted the service, and tried wrong names and ports.",
     "go2rtc served a 1280x720 h264 restream. 100 frames decoded in 10.7 s. The API showed one producer and one consumer. After restart the stream returned. Unknown stream: 404. Wrong port 8557: refused.",
     "You do not need a real camera to test the video path. A fake stream proves the same path.",
     "evidence/labs_docker/m07_go2rtc_service.txt"),
    ("08", "Motion experiment matrix",
     "Frigate first finds <b>motion</b> and only then runs the detector. This module measures how the mask and the threshold change motion.",
     "Ran a matrix of mask on/off and threshold values, then flashed the scene bright white to test the lightning filter.",
     "The mask cut motion area from 10,507 to 6,573. Threshold 3 raised the area to 12,830; threshold 30 lowered it to 9,975. A white flash (brightness 134 to 235) did not stop motion or events.",
     "Motion settings decide how much work the detector does. The lightning filter only recalibrates; it does not block events.",
     "evidence/labs_docker/m08_motion_matrix.md"),
    ("09", "Detector truth experiment",
     "Does the detector really see a dog as a dog and a person as a person? This module checked that with real footage.",
     "Downloaded two free (CC0) clips of a dog and of people. Added a temporary camera dog_cam and the dog label, replayed both clips, then ran the model on 9 single frames. The temporary camera was removed after the test.",
     "Dog clip: 3 dog events at 0.740 to 0.750. Person clip: 12 person events at 0.705 to 0.769. No mixed labels. A snapshot showed dog at 75%. The motion threshold had to be lowered from 25 to 10, because the dog moved too little.",
     "The detector works on real footage, but motion settings matter as much as object size. One frame is weak evidence; a full clip is better.",
     "evidence/labs_docker/m09_detector_truth.txt"),
    ("10", "Event lifecycle drill",
     "One detection becomes many separate pieces: an API record, a database row, an image, a video clip and a review item. This module follows one event through all of them.",
     "Picked one event and checked all 5 artefacts. Also read the database columns.",
     "All 5 artefacts matched. The clip was 562 KB. The top_score and score columns were empty; the real score sits inside the data JSON. No .mp4 file exists on disk; the clip is cut from recordings when requested.",
     "Do not look for one file per event. The database and the recordings folder work together.",
     "evidence/labs_docker/m10_event_lifecycle.json"),
    ("11", "Zone experiment set",
     "A zone is a drawn area, such as a loading dock. This module tests how zones change events and snapshots.",
     "Ran zones in config, checked the event zones field, then deleted a zone on purpose.",
     "Zone dock_person produced 6 of 6 snapshots; objects outside the zone produced none. After deleting the zone, config validation passed, the app started, 6 events came in and 0 snapshots were made.",
     "A missing zone fails silently. Check snapshots after any zone change.",
     "evidence/labs_docker/m11_zone_evidence.md"),
    ("12", "Evidence assembly drill",
     "Turn events into a bundle you can hand to someone else, with a checksum to prove it did not change.",
     "Exported evidence through the API and saved the sha256. Then tested deleting by tier.",
     "Export: 5.59 MB, 82.17 s, h264 720p, sha256 saved. Deleting alerts and detections alone removed nothing (the motion tier held them). All tiers at 0 reduced 687 files and 444 MB to 4 files and 2.8 MB.",
     "Delete rules act on the highest tier that keeps a file. Test deletions on a copy.",
     "evidence/labs_docker/m12_evidence_bundle.md"),
    ("13", "Schema and lifecycle",
     "The database is the record of truth. This module checks its tables, then does a full backup, delete and restore drill.",
     "Read the schema, made a sqlite backup, deleted one event through the API, then stopped Frigate, restored the database and started it again.",
     "15 tables, 41 migrations, integrity ok, 306 events. Backup 3.5 MB (sha256 saved). API delete removed the event and its snapshot, thumbnail and clip (row count 306 to 305). Restore brought the event row back, migrations and the admin user intact, login 200.",
     "A database backup is not a media backup. After restore the event row returned but its erased snapshot stayed 404. Back up the media folder too.",
     "evidence/labs_docker/m13_db_drill.txt"),
    ("14", "API verification suite",
     "The web UI talks to Frigate through an HTTP API. This module calls 79 API cases and records the answers.",
     "Wrote a Python suite and ran it against the live stack, including TLS login and bad requests.",
     "79 of 79 cases ran as expected, 59 answered 200, latency 2 to 2,891 ms. TLS login 200 with cookie. Negatives: 401 without cookie, 422 bad parameters, 404 bad ids, 405 wrong method. Some routes fail by feature gate, not bad input: semantic search is off (400), export without a camera gives 404.",
     "Record real status codes. They are the contract the UI and other systems depend on.",
     "evidence/labs_docker/m14_api_suite.txt"),
    ("15", "MQTT drill",
     "MQTT is a small message bus. Home Assistant and other tools listen on it. This module checks what Frigate publishes.",
     "Subscribed to the broker, captured messages, then stopped the broker and started it again.",
     "Retained frigate/available online. 5 event messages in 40 s, full payload shape captured. During the outage Frigate retried every 10 s; after restart 17 messages arrived in 20 s. The 3 events created during the outage were never sent later.",
     "A short broker outage loses messages. There is no backfill.",
     "evidence/labs_docker/m15_mqtt_drill.txt"),
    ("16", "Feature trace drill",
     "Follow one feature from the web page down to the server code.",
     "Traced page, view, hook and the /events handler, then tried an invented file name as a control.",
     "The full path was found in the code. The invented Review.tsx file does not exist.",
     "This trace method shows quickly whether a feature is real and where to change it.",
     "evidence/m16_feature_trace.md"),
    ("17", "Notification pipeline",
     "Notifications must not spam. This module tests duplicate handling and cooldown rules.",
     "Ran a duplicate storm of 5 messages, then a cooldown of 61 s, plus wrong camera, daytime, dog and broker-down cases.",
     "5 duplicates produced 1 row. After the 61 s cooldown a second row appeared. All other cases produced no notification, except one liveness alert.",
     "A small rule set prevents alert storms without extra software.",
     "evidence/prototype_results.json"),
    ("18", "Extension survey",
     "How would you add a new detector? This module surveys the plugin points.",
     "Read the detector base class and traced the Ollama plugin. Looked for an SMS plugin.",
     "Detector base class and Ollama plugin path confirmed. No SMS plugin exists.",
     "Extensions plug in at the detector base class. A missing plugin is easy to prove.",
     "evidence/m18_extension_survey.md"),
    ("19", "Correlation prototype",
     "Two cameras that see the same person should produce one incident, not two. This module tests that rule.",
     "Wrote a small prototype: two cameras, 8 s apart, same label on adjacent cameras.",
     "8 s gap, same label, adjacent cameras: 1 incident. 30 s gap, different label or non-adjacent cameras: 2 incidents. A summary without the summary key was rejected.",
     "Simple time and place rules remove double counting.",
     "evidence/prototype_results.json"),
    ("20", "Deployment lab",
     "Run the real system with Docker Compose and check every public entry point.",
     "Started compose (frigate and mosquitto), checked container health, version, TLS login, internal port and camera rate.",
     "Both containers healthy. /api/version 0.19.0-5cbfe3be. TLS 8971: login 200, no cookie 401. Port 5000 stays internal. Cameras at 5 fps. Two config tests failed on purpose: cap_drop: [ALL] breaks the image start, and live is not a valid input role (roles are detect, record, record_sub, audio).",
     "Deployment is proven by entry points, not by containers being up.",
     "evidence/labs_docker/m20_lab_evidence.md"),
    ("21", "Verifier number 4",
     "A verifier is a check that decides pass or fail from data, with no human judgement.",
     "Ran the check on a known person clip, then on a dog clip, an object outside the zone, and a tampered database row.",
     "The known person clip passed and API matched the database. The dog clip gave no person. The object outside the zone gave no hit. The tampered row was caught.",
     "A verifier must also fail correctly. Negative cases prove the check is real.",
     "evidence/verifier_04/"),
    ("22", "Operations dashboard",
     "A small page that shows camera health, recent events and incidents in one place.",
     "Built a stdlib Python dashboard and ran it as a service on http://127.0.0.1:8099. It reads the Frigate API live.",
     "2 cameras healthy, 40 events sampled (26 person, 14 car), 28 incidents. The trace from event to review to evidence worked; the thumbnail and clip returned 200. A new event appeared in a 12 s refresh window. Unknown trace id: 404.",
     "A thin dashboard over the API is enough for daily checks. No browser was installed, so the page was checked as HTML and HTTP, not viewed.",
     "evidence/labs_docker/m22_dashboard_live.txt"),
    ("23", "Security drill",
     "Try to break the login and the API on purpose, and record what holds and what does not.",
     "Ran 38 cases against the live stack: no cookie, bad and tampered tokens, path traversal, SQL injection, role checks, headers and open ports.",
     "28 controls held: no cookie 401, tampered token 401, path traversal 400, SQL injection 401, viewer role 403 on admin routes, cookie HttpOnly and Secure, secret files mode 600. 10 findings: no login lockout or 429, a token still works after logout (200), no CSP, no X-Frame-Options, no HSTS, self-signed certificate, port 5000 and MQTT open on 0.0.0.0, anonymous MQTT, no broker auth.",
     "List findings plainly. A finding is not a failure of the lab; it is the result.",
     "evidence/labs_docker/m23_live_auth.txt"),
    ("24", "Load curve",
     "How much CPU does the system use when cameras are added?",
     "Ran 1, 2 and 3 cameras and read CPU and detection rates from the stats API.",
     "1 to 3 cameras: detector CPU 150% to 261%; per-camera detection 30.4 to 23.2 regions/s. Setting detect.fps to 10 gave a 10 fps camera but no more inference.",
     "The CPU detector is the bottleneck. With no hardware acceleration the 8-camera figure is a model, not a measurement.",
     "evidence/labs_docker/m24_load_curve.md"),
    ("25", "Disaster recovery",
     "Can you rebuild the system after losing the config and after killing a process?",
     "Backed up the config, ran compose down, deleted the config, restored it and started again. Then killed the detector with kill -9.",
     "Config backup 4 MB. API ready 14 s after restore, events went from 215 to 216, users intact, login 200, cameras reconnected. After kill -9 the detector PID went 890 to 898 and detection resumed.",
     "Recovery works, and the measured times give a real recovery budget.",
     "evidence/labs_docker/m25_drill_report.md"),
    ("26", "Dry-run the deal",
     "Present the work as a sales or delivery meeting.",
     "Not run. This module is a team role-play with no technical step.",
     "No evidence. It stays open on purpose.",
     "It needs more than one person, so one engineer cannot execute it alone.",
     "-"),
]

DRIFT = [
    ("02, 05", "Version lookup", "The handbook greps pyproject.toml, but VERSION lives in Makefile line 4: 0.19.0."),
    ("04", "Worker count", "Handbook says 12 start_* methods. The commit has 14."),
    ("05, 23", "nginx hardening", "Only X-Content-Type-Options and Referrer-Policy are set. CSP and X-Frame-Options are absent by design, for Home Assistant iframes."),
    ("05", "Package count", "About 35 claimed, 40 actual. This is a rounded number, so only a note."),
    ("10", "top_score column", "The column exists but is empty. The score is inside the data JSON."),
    ("10, 12", "Clip on disk", "No event .mp4 is stored. The clip is cut from recordings when requested."),
    ("11", "Deleted zone", "A deleted zone still passes validation. Events keep coming, snapshots stop silently."),
    ("12", "Export needs a camera", "GET /api/export without a camera answers 404 Camera not found."),
    ("08, 24", "detection_fps", "It counts detection regions, not frames. A 5 fps camera reports about 30."),
    ("09", "Motion threshold", "The low-motion dog clip gave 0 events at threshold 25 and 3 events at threshold 10."),
    ("13", "DB backup scope", "A database backup does not contain media files. Back up the media folder too."),
    ("14", "Feature gates", "Some routes fail because a feature is off, not because input is bad."),
    ("20", "Compose limits", "cap_drop: [ALL] breaks startup, and live is not a valid input role."),
]

LIMITS = [
    "No browser is installed. The web UI was checked by HTTP and login only, never seen on a screen.",
    "No hardware acceleration: no /dev/dri, so the detector runs on the CPU.",
    "Cameras are looping video clips, not live cameras. A person changing track or a still object cannot be tested this way.",
    "The load curve covers 1 to 3 cameras. The 8-camera figure is a model, not a measurement.",
    "Module 26 is a team role-play and was not run.",
]


def cover(story):
    story += [Spacer(1, 45 * mm),
              P("VisionGuard / Frigate", "title"),
              P("Hands-on lab guide for beginners", "sub"),
              Spacer(1, 8 * mm),
              P("All modules from 01 to 26, explained in plain words.<br/>"
                "Results come from real runs on this computer on 2026-12-12 and 2026-12-14.", "sub"),
              Spacer(1, 18 * mm)]
    rows = [["Software under test", "Frigate 0.19.0, commit 5cbfe3be"],
            ["Test computer", "Linux, Docker 29.1.3, CPU detector only"],
            ["Modules executed", "25 of 26 (module 26 is a role-play)"],
            ["Partial modules left", "0"],
            ["Evidence folder", "evidence/ (index: evidence/INDEX.md)"]]
    t = Table(rows, colWidths=[55 * mm, 95 * mm])
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 9.5),
        ("FONT", (1, 0), (1, -1), "Helvetica", 9.5),
        ("TEXTCOLOR", (0, 0), (0, -1), ACCENT),
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [t, PageBreak()]


def intro(story):
    story += [P("How to read this guide", "h1"),
              P("This guide has one short section for every module of the handbook. "
                "Each section has the same four parts: <b>what it is about</b>, "
                "<b>what was run</b>, <b>the real result</b>, and <b>why it matters</b>. "
                "The evidence path at the end of each section points to the saved output "
                "in the project folder.", "body"),
              P("The words in this guide are simple on purpose. You do not need to know "
                "how video, databases or networks work inside. Every number below was "
                "measured on this computer and saved as a file.", "body"),
              P("Words used in this guide", "h2")]
    terms = [("Frigate", "The open-source program that watches cameras and detects objects."),
             ("Codec", "The method a video file uses to store pictures, for example h264 or HEVC."),
             ("RTSP", "A common network address for a live camera stream."),
             ("Detector", "The part that finds objects in a picture, for example a person or a car."),
             ("Event", "One recorded detection, with a time, a camera, a label and a score."),
             ("Score", "How sure the detector is, from 0 to 1. 0.75 means 75 percent sure."),
             ("Zone", "A drawn area on the camera picture, such as a door or a dock."),
             ("Motion", "Change between pictures. Frigate runs the detector only where it sees motion."),
             ("MQTT", "A small message bus that other programs use to hear about events."),
             ("API", "The web addresses the user interface calls to get data."),
             ("Docker", "A way to run a program in a sealed box, called a container."),
             ("go2rtc", "A small video relay that can restream a camera to other programs."),
             ("Checksum (sha256)", "A fingerprint of a file. If the file changes, the fingerprint changes."),
             ("Drift", "A difference between what a document says and what the code really does.")]
    rows = [[P("<b>Word</b>", "cell"), P("<b>Meaning</b>", "cell")]] + \
           [[P("<b>%s</b>" % w, "cell"), P(d, "cell")] for w, d in terms]
    t = Table(rows, colWidths=[32 * mm, 118 * mm], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                           ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story += [t, PageBreak()]


def summary_table(story):
    story += [P("All modules at a glance", "h1"),
              P("PASS means the module was executed on this computer and its output was saved. "
                "All 25 technical modules passed. Module 26 was not run, on purpose.", "body")]
    marks = {"01": "PASS", "02": "PASS", "03": "PASS", "04": "PASS", "05": "PASS",
             "06": "PASS", "07": "PASS", "08": "PASS", "09": "PASS", "10": "PASS",
             "11": "PASS", "12": "PASS", "13": "PASS", "14": "PASS", "15": "PASS",
             "16": "PASS", "17": "PASS", "18": "PASS", "19": "PASS", "20": "PASS",
             "21": "PASS", "22": "PASS", "23": "PASS", "24": "PASS (limit)",
             "25": "PASS", "26": "NOT RUN"}
    rows = [[P("<b>#</b>", "cell"), P("<b>Module</b>", "cell"), P("<b>Status</b>", "cell")]]
    for num, title, *_ in MODULES:
        rows.append([P(num, "cell"), P(title, "cell"), P(marks[num], "cell")])
    t = Table(rows, colWidths=[14 * mm, 112 * mm, 26 * mm], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                           ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    story += [t, PageBreak()]


def module_sections(story):
    story += [P("The modules in detail", "h1")]
    for num, title, about, ran, result, matters, ev in MODULES:
        block = [P("Module %s - %s" % (num, title), "h2"),
                 P("<b>What it is about.</b> " + about, "body"),
                 P("<b>What was run.</b> " + ran, "body"),
                 P("<b>Result.</b> " + result, "body"),
                 P("<b>Why it matters.</b> " + matters, "body"),
                 P("Evidence: " + ev, "small"),
                 Spacer(1, 4 * mm)]
        story.append(KeepTogether(block))


def tail(story):
    story += [PageBreak(), P("Where the handbook and the code differ", "h1"),
              P("The handbook is a teaching document, so some statements are out of date. "
                "Every difference below was seen in the code or in a live run.", "body")]
    rows = [[P("<b>Module</b>", "cell"), P("<b>Topic</b>", "cell"), P("<b>What is really true</b>", "cell")]]
    for m, topic, text in DRIFT:
        rows.append([P(m, "cell"), P(topic, "cell"), P(text, "cell")])
    t = Table(rows, colWidths=[18 * mm, 32 * mm, 100 * mm], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                           ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story += [t, Spacer(1, 6 * mm)]

    story += [P("What could not be checked on this computer", "h1")]
    story += bullets(LIMITS)
    story += [Spacer(1, 4 * mm),
              P("These limits do not remove a PASS. They say what the PASS does not cover.", "body")]

    story += [P("What is in the project folder", "h1")]
    rows = [[P("<b>Path</b>", "cell"), P("<b>What it holds</b>", "cell")]]
    for a, b in [("REPORT.md", "The full technical report with all numbers."),
                 ("SETUP.md", "How to start and stop the system."),
                 ("evidence/INDEX.md", "Table of every evidence file and what it shows."),
                 ("evidence/labs_docker/", "Output of the Docker-based labs, modules 06 to 25."),
                 ("evidence/", "Output of the source and prototype labs."),
                 ("bin/", "Scripts that repeat each lab."),
                 ("backup/", "Database backup from module 13 and the admin password file."),
                 ("docker-config/config.yml", "The running Frigate configuration."),
                 ("VisionGuard_Modules_1-26_Beginners_Guide.pdf", "This document.")]:
        rows.append([P(a, "cell"), P(b, "cell")])
    t = Table(rows, colWidths=[60 * mm, 90 * mm], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                           ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cccccc")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story += [t]

    story += [P("How to open the system yourself", "h1"),
              P("The web interface with live video and detections is at "
                "<b>https://127.0.0.1:8971/</b>. Use https. The certificate is self-signed, "
                "so the browser shows a warning; continue past it. The user name is admin and "
                "the password is in backup/admin-password.txt.", "body"),
              P("The small operations page from module 22 is at <b>http://127.0.0.1:8099/</b>. "
                "It shows health, events and incidents, but it does not play video.", "body")]
    story += [P("How to repeat a lab", "h1"),
              P("Open a terminal in the project folder and run the start script once:", "body"),
              P("<font face='Courier'>cd ~/Downloads/visionguard-lab<br/>"
                "./bin/start_docker_lab.sh</font>", "body"),
              P("Then run the script of the module you want, for example:", "body"),
              P("<font face='Courier'>python3 bin/lab14_api_suite.py<br/>"
                "python3 bin/lab23_auth_attacks.py</font>", "body"),
              P("Each script writes its output under evidence/. Do not rebuild the Docker image; "
                "it is already built.", "body")]


def build():
    doc = BaseDocTemplate(OUT, pagesize=A4,
                          leftMargin=20 * mm, rightMargin=20 * mm,
                          topMargin=18 * mm, bottomMargin=20 * mm,
                          title="VisionGuard / Frigate - hands-on lab guide for beginners",
                          author="VisionGuard lab")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
    doc.addPageTemplates([PageTemplate(id="all", frames=[frame], onPage=footer)])
    story = []
    cover(story)
    intro(story)
    summary_table(story)
    module_sections(story)
    tail(story)
    doc.build(story)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
