"""
TREMORSHIELD - Web Data Collection Backend

Browser replacement for mouse_logger.py + task_protocol_gui.py.
Participants open a link, do the task protocol in their browser, and their
mouse events stream to this server over a WebSocket as they go (so almost
nothing is lost if a tab crashes mid-session, unlike a purely local buffer).

Output schema is IDENTICAL to the desktop pipeline, so synthetic_tremor.py
and everything downstream needs zero changes:
timestamp,x,y,dx,dy,velocity,acceleration,event,button,drag,task,session_id,user_id
"""

import csv
import io
import os
import shutil
import tempfile
import time
import uuid
import base64
import json
import hmac
import hashlib
import secrets
import asyncio
import math
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Header
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.background import BackgroundTask

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("TREMORSHIELD_DATA_DIR", BASE_DIR / "data" / "raw")).expanduser().resolve()
FRONTEND_DIR = BASE_DIR / "frontend"
DATA_DIR.mkdir(parents=True, exist_ok=True)

ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN")
MAX_MESSAGE_BYTES = 1_000_000
MAX_EVENTS_PER_MESSAGE = 4096
MAX_BUFFERED_EVENTS_PER_SESSION = 250_000
# Brevo HTTP API settings. This uses HTTPS (port 443), so it works on
# hosting platforms that block direct SMTP connections.
BREVO_API_KEY = os.environ.get("BREVO_API_KEY")
BREVO_SENDER_EMAIL = os.environ.get("BREVO_SENDER_EMAIL")
BREVO_SENDER_NAME = os.environ.get("BREVO_SENDER_NAME", "TREMORSHIELD")
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL")

HEADER = ["timestamp", "elapsed_sec", "dt",
          "user_id", "session_id", "trial_id",
          "task", "action_type", "event", "button", "drag",
          "x", "y", "dx", "dy", "velocity", "acceleration", "direction_change",
          "target_x", "target_y", "target_width", "target_height", "target_id",
          "screen_width", "screen_height"]

# ---------------------------------------------------------------------------
# Same task table as task_protocol_gui.py (minus Tkinter rendering details;
# the frontend draws targets itself). Single source of truth served to the
# browser via GET /api/tasks so instructions/durations never drift.
# ---------------------------------------------------------------------------
TASK_ORDER = [
    "normal", "fast", "slow", "click", "double_click",
    "drag", "target_selection", "precision", "idle",
]

TASK_INFO = {
    "normal": {"duration": 30, "instructions": "Track the moving target with your mouse.\nFollow it at a comfortable, natural speed."},
    "fast": {"duration": 30, "instructions": "Track the moving target with your mouse.\nFollow the target as quickly and accurately as you can."},
    "slow": {"duration": 30, "instructions": "Track the moving target with your mouse.\nFollow it slowly and smoothly without rushing."},
    "click": {"duration": 30, "instructions": "Click the red target circle repeatedly.\nClick at whatever pace feels natural."},
    "double_click": {"duration": 30, "instructions": "Double-click the red target circle repeatedly."},
    "drag": {"duration": 30, "instructions": "Click and drag the blue square into the green box.\nRelease it inside, then drag it back out and repeat."},
    "target_selection": {"duration": 30, "instructions": "Click each orange target as soon as it appears.\nTargets vary in size and distance."},
    "precision": {"duration": 30, "instructions": "Make small, careful movements and clicks\nconfined to the marked box in the center."},
    "idle": {"duration": 30, "instructions": "Rest your hand on the mouse.\nDo not move it intentionally for the full duration."},
}


class StartSessionRequest(BaseModel):
    user_id: str
    session_id: int


@dataclass
class ServerSession:
    session_uuid: str
    user_id: str
    session_id: int
    out_dir: Path
    session_token_sha256: str = ""
    rows: list = field(default_factory=list)
    total_events: int = 0
    lock: Lock = field(default_factory=Lock)
    drag_active: bool = False
    last_t: float = None
    last_x: float = None
    last_y: float = None
    last_v: float = None
    last_dx: float = None
    last_dy: float = None
    task_start_t: float = None
    trial_id: int = None
    screen_width: int = None
    screen_height: int = None
    finished: bool = False
    active_websocket: bool = False

    def record(self, t, x, y, event, button="none", trial_id=None,
               target_x=None, target_y=None, target_width=None, target_height=None,
               target_id=None, screen_width=None, screen_height=None):
        with self.lock:
            if event == "press":
                self.drag_active = True
            elif event == "release":
                self.drag_active = False

            if self.last_t is None:
                dt = 0.0
                dx = dy = 0.0
                velocity = 0.0
                acceleration = 0.0
                direction_change = 0.0
            else:
                dt = max(t - self.last_t, 1e-4)
                dx = x - self.last_x
                dy = y - self.last_y
                velocity = (dx ** 2 + dy ** 2) ** 0.5 / dt
                acceleration = (velocity - (self.last_v or 0.0)) / dt
                if self.last_dx is not None and self.last_dy is not None and (self.last_dx != 0 or self.last_dy != 0) and (dx != 0 or dy != 0):
                    import math
                    dot = self.last_dx * dx + self.last_dy * dy
                    mag = math.hypot(self.last_dx, self.last_dy) * math.hypot(dx, dy)
                    direction_change = math.acos(max(-1.0, min(1.0, dot / mag))) if mag else 0.0
                else:
                    direction_change = 0.0

            if self.task_start_t is None or (trial_id is not None and trial_id != self.trial_id):
                self.task_start_t = t
            if trial_id is not None:
                self.trial_id = trial_id
            if screen_width is not None:
                self.screen_width = screen_width
            if screen_height is not None:
                self.screen_height = screen_height

            action_type = {
                "move": "mouse_move",
                "press": "button_press",
                "release": "button_release",
                "double_click": "double_click",
            }.get(event, event)
            elapsed_sec = max(0.0, t - self.task_start_t)

            self.rows.append([
                t, elapsed_sec, dt,
                self.user_id, self.session_id, self.trial_id,
                self.current_task, action_type, event, button, self.drag_active,
                x, y, dx, dy, velocity, acceleration, direction_change,
                target_x, target_y, target_width, target_height, target_id,
                self.screen_width, self.screen_height,
            ])
            self.total_events += 1
            self.last_t, self.last_x, self.last_y, self.last_v = t, x, y, velocity
            self.last_dx, self.last_dy = dx, dy

    current_task: str = "idle"

    def pop_rows_for_task(self, task_name):
        with self.lock:
            matching = [r for r in self.rows if r[6] == task_name]
            self.rows = [r for r in self.rows if r[6] != task_name]
        return matching

    def write_csv(self, rows, task_name):
        if task_name not in TASK_INFO:
            raise ValueError("Unknown task name.")
        self.out_dir.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%dT%H%M%S")
        path = self.out_dir / (
            f"session_{self.session_uuid}_s{self.session_id:02d}_"
            f"{task_name}_{stamp}_{uuid.uuid4().hex}.csv"
        )
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(HEADER)
            writer.writerows(rows)
        return path


SESSIONS: dict[str, ServerSession] = {}
SESSIONS_LOCK = Lock()

app = FastAPI(title="TREMORSHIELD Web Collector")


def require_admin_token(token):
    if not ADMIN_TOKEN:
        raise HTTPException(503, "Admin endpoints are disabled until ADMIN_TOKEN is configured.")
    if not isinstance(token, str) or not hmac.compare_digest(token, ADMIN_TOKEN):
        raise HTTPException(403, "bad token")


@app.get("/api/tasks")
def get_tasks():
    return {"task_order": TASK_ORDER, "task_info": TASK_INFO}


@app.post("/api/start_session")
def start_session(req: StartSessionRequest):
    if not req.user_id.strip() or len(req.user_id) > 128 or req.session_id < 0:
        raise HTTPException(422, "user_id must be non-empty (max 128 characters) and session_id non-negative")
    session_uuid = uuid.uuid4().hex
    session_token = secrets.token_urlsafe(32)
    # Use the server-generated opaque ID for filesystem paths, never client input.
    out_dir = DATA_DIR / f"session_{session_uuid}"
    sess = ServerSession(
        session_uuid=session_uuid, user_id=req.user_id,
        session_id=req.session_id, out_dir=out_dir,
        session_token_sha256=hashlib.sha256(session_token.encode("utf-8")).hexdigest(),
    )
    with SESSIONS_LOCK:
        SESSIONS[session_uuid] = sess
    return {"session_uuid": session_uuid, "session_token": session_token}


@app.websocket("/ws/{session_uuid}")
async def ws_endpoint(websocket: WebSocket, session_uuid: str):
    await websocket.accept()
    try:
        auth_text = await asyncio.wait_for(websocket.receive_text(), timeout=10)
        if len(auth_text.encode("utf-8")) > 1024:
            await websocket.close(code=1009)
            return
        auth_message = json.loads(auth_text)
    except (asyncio.TimeoutError, json.JSONDecodeError, WebSocketDisconnect):
        await websocket.close(code=1008)
        return
    supplied_token = auth_message.get("token") if isinstance(auth_message, dict) and auth_message.get("type") == "authenticate" else None
    if not isinstance(supplied_token, str) or not 40 <= len(supplied_token) <= 128:
        await websocket.close(code=1008)
        return
    supplied_hash = hashlib.sha256(supplied_token.encode("utf-8")).hexdigest()
    reason = None
    with SESSIONS_LOCK:
        sess = SESSIONS.get(session_uuid)
        if sess is None:
            reason = "invalid session credentials"
        elif not hmac.compare_digest(supplied_hash, sess.session_token_sha256):
            reason = "invalid session credentials"
        elif sess.finished:
            reason = "session is already finished"
        elif sess.active_websocket:
            reason = "session already has an active connection"
        else:
            sess.active_websocket = True
    if sess is None:
        await websocket.send_json({"type": "error", "message": reason})
        await websocket.close()
        return
    if reason:
        await websocket.send_json({"type": "error", "message": reason})
        await websocket.close(code=1008)
        return

    try:
        await websocket.send_json({"type": "authenticated"})
        while True:
            raw_message = await websocket.receive_text()
            if len(raw_message.encode("utf-8")) > MAX_MESSAGE_BYTES:
                await websocket.send_json({"type": "error", "message": "message too large"})
                await websocket.close(code=1009)
                return
            try:
                msg = json.loads(raw_message)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "invalid JSON"})
                continue
            if not isinstance(msg, dict):
                await websocket.send_json({"type": "error", "message": "message must be an object"})
                continue
            mtype = msg.get("type")

            if mtype == "events":
                task = msg.get("task")
                events = msg.get("events")
                if not isinstance(task, str) or task not in TASK_INFO:
                    await websocket.send_json({"type": "error", "message": "unknown task"})
                    continue
                if not isinstance(events, list) or len(events) > MAX_EVENTS_PER_MESSAGE:
                    await websocket.send_json({"type": "error", "message": "invalid or oversized events list"})
                    continue
                if sess.total_events + len(events) > MAX_BUFFERED_EVENTS_PER_SESSION:
                    await websocket.send_json({"type": "error", "message": "session event limit exceeded"})
                    await websocket.close(code=1008)
                    return
                invalid = None
                previous_t = sess.last_t
                for ev in events:
                    if not isinstance(ev, dict) or not {"t", "x", "y", "event", "screen_width", "screen_height"}.issubset(ev):
                        invalid = "event is missing required fields"
                        break
                    if not isinstance(ev["event"], str) or ev["event"] not in {"move", "press", "release", "double_click"}:
                        invalid = "unknown event name"
                        break
                    numeric_fields = ["t", "x", "y", "screen_width", "screen_height"]
                    numeric_fields.extend(k for k in ("target_x", "target_y", "target_width", "target_height") if ev.get(k) is not None)
                    if any(not isinstance(ev[key], (int, float)) or isinstance(ev[key], bool) for key in numeric_fields):
                        invalid = "event measurements must be JSON numbers"
                        break
                    try:
                        values = {key: float(ev[key]) for key in numeric_fields}
                    except (TypeError, ValueError, KeyError):
                        invalid = "event contains a non-numeric measurement"
                        break
                    if not all(math.isfinite(value) for value in values.values()):
                        invalid = "event contains a non-finite measurement"
                        break
                    trial_id = ev.get("trial_id")
                    if not isinstance(trial_id, int) or isinstance(trial_id, bool) or trial_id < 0:
                        invalid = "trial_id must be a non-negative integer"
                        break
                    if ev.get("target_id") is not None and (
                        not isinstance(ev["target_id"], str) or len(ev["target_id"]) > 128
                    ):
                        invalid = "target_id must be text up to 128 characters"
                        break
                    if values["screen_width"] <= 0 or values["screen_height"] <= 0 or not (
                        0 <= values["x"] < values["screen_width"] and 0 <= values["y"] < values["screen_height"]
                    ):
                        invalid = "event coordinates or screen dimensions are out of bounds"
                        break
                    if previous_t is not None and values["t"] < previous_t:
                        invalid = "event timestamp moved backwards"
                        break
                    previous_t = values["t"]
                    if not isinstance(ev.get("button", "none"), str) or ev.get("button", "none") not in {"none", "left", "right", "middle", "unknown"}:
                        invalid = "unknown button name"
                        break
                if invalid:
                    await websocket.send_json({"type": "error", "message": invalid})
                    continue
                sess.current_task = task
                for ev in events:
                    sess.record(
                        t=ev["t"], x=ev["x"], y=ev["y"],
                        event=ev["event"], button=ev.get("button", "none"),
                        trial_id=ev.get("trial_id"),
                        target_x=ev.get("target_x"), target_y=ev.get("target_y"),
                        target_width=ev.get("target_width"), target_height=ev.get("target_height"),
                        target_id=ev.get("target_id"),
                        screen_width=ev.get("screen_width"), screen_height=ev.get("screen_height"),
                    )

            elif mtype == "end_task":
                task = msg.get("task")
                if not isinstance(task, str) or task not in TASK_INFO:
                    await websocket.send_json({"type": "error", "message": "unknown task"})
                    continue
                rows = sess.pop_rows_for_task(task)
                if not rows:
                    await websocket.send_json({"type": "task_saved", "task": task, "rows": 0, "path": None})
                    continue
                path = sess.write_csv(rows, task)
                await websocket.send_json({"type": "task_saved", "task": task, "rows": len(rows), "path": str(path)})

            elif mtype == "finish":
                already_finished = False
                with SESSIONS_LOCK:
                    if sess.finished:
                        already_finished = True
                    else:
                        sess.finished = True
                if already_finished:
                    await websocket.send_json({"type": "error", "message": "session is already finished"})
                    break
                # flush anything left (e.g. idle task not explicitly ended)
                remaining_tasks = {r[6] for r in sess.rows}
                for t in remaining_tasks:
                    rows = sess.pop_rows_for_task(t)
                    sess.write_csv(rows, t)
                combined_path = combine_session_csvs(sess)
                zip_path = zip_session(sess)
                emailed, email_error = try_email_zip(zip_path, combined_path, sess)
                if emailed:
                    message = "Session data saved and emailed to the study admin."
                elif email_error:
                    message = "Session data saved on the server, but the email could not be sent. The study admin can download it from the admin endpoint."
                else:
                    message = "Session data saved on the server. Email is not configured."
                await websocket.send_json({
                    "type": "finished",
                    "emailed": emailed,
                    "message": message,
                })
                break
            else:
                await websocket.send_json({"type": "error", "message": "unknown message type"})

    except WebSocketDisconnect:
        # Participant closed the tab mid-task. Whatever was already sent in
        # earlier "events" batches is safely on disk/in memory; only the
        # batch currently in flight (at most ~150ms of movement) is lost.
        if not sess.finished:
            remaining_tasks = {r[6] for r in sess.rows}
            for t in remaining_tasks:
                rows = sess.pop_rows_for_task(t)
                sess.write_csv(rows, t)
    finally:
        with SESSIONS_LOCK:
            sess.active_websocket = False


def zip_session(sess: ServerSession) -> Path:
    zip_path = sess.out_dir.with_suffix(".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for csv_file in sorted(sess.out_dir.glob("*.csv")):
            zf.write(csv_file, arcname=csv_file.name)
    return zip_path


def combine_session_csvs(sess: ServerSession) -> Path:
    """Create one combined CSV for convenient analysis/email."""
    combined = sess.out_dir / f"session_{sess.session_uuid}_s{sess.session_id:02d}_ALL_TASKS.csv"
    csv_files = sorted(sess.out_dir.glob("*.csv"))
    # Do not include an old combined file if a session is retried.
    csv_files = [p for p in csv_files if p != combined]
    with open(combined, "w", newline="", encoding="utf-8") as out_f:
        writer = csv.writer(out_f)
        writer.writerow(HEADER)
        for csv_file in csv_files:
            with open(csv_file, newline="", encoding="utf-8") as in_f:
                reader = csv.reader(in_f)
                next(reader, None)
                writer.writerows(reader)
    return combined


def _brevo_attachment(path: Path):
    with open(path, "rb") as f:
        content = base64.b64encode(f.read()).decode("ascii")
    return {"name": path.name, "content": content}


def _send_email_brevo(zip_path: Path, combined_path: Path, sess: ServerSession):
    """Send session data through Brevo's HTTPS API (TCP 443)."""
    payload = {
        "sender": {
            "name": BREVO_SENDER_NAME,
            "email": BREVO_SENDER_EMAIL,
        },
        "to": [{"email": ADMIN_EMAIL}],
        "subject": f"TREMORSHIELD data — {sess.user_id} session {sess.session_id}",
        "textContent": (
            f"TREMORSHIELD session data for participant {sess.user_id}, "
            f"session {sess.session_id}.\n\n"
            "Attachments: one combined CSV and the ZIP containing the "
            "individual task CSV files."
        ),
        "attachment": [
            _brevo_attachment(zip_path),
            _brevo_attachment(combined_path),
        ],
    }

    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=body,
        method="POST",
        headers={
            "accept": "application/json",
            "api-key": BREVO_API_KEY,
            "content-type": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            response_body = response.read().decode("utf-8", errors="replace")
            if 200 <= response.status < 300:
                print(f"[email] sent successfully to {ADMIN_EMAIL} via Brevo HTTPS")
                return True, None
            return False, f"Brevo HTTP {response.status}: {response_body}"
    except urllib.error.HTTPError as e:
        details = e.read().decode("utf-8", errors="replace")
        return False, f"Brevo HTTP {e.code}: {details}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def try_email_zip(zip_path: Path, combined_path: Path, sess: ServerSession):
    """Email the ZIP archive and combined CSV through Brevo's HTTPS API.

    Returns (success, error_message). If the Brevo settings are absent,
    returns (False, None) so email remains optional.
    """
    if not (BREVO_API_KEY and BREVO_SENDER_EMAIL and ADMIN_EMAIL):
        return False, None

    return _send_email_brevo(zip_path, combined_path, sess)


# ---------------------------------------------------------------------------
# Email test endpoint. Useful for verifying Brevo settings before collecting
# participant data.
# ---------------------------------------------------------------------------
@app.post("/admin/test_email")
def test_email(token: str = Header(..., alias="X-Admin-Token")):
    require_admin_token(token)
    if not (BREVO_API_KEY and BREVO_SENDER_EMAIL and ADMIN_EMAIL):
        raise HTTPException(
            400,
            "BREVO_API_KEY, BREVO_SENDER_EMAIL and ADMIN_EMAIL are not configured",
        )

    # Use a tiny text-only test request rather than attaching session files.
    payload = {
        "sender": {
            "name": BREVO_SENDER_NAME,
            "email": BREVO_SENDER_EMAIL,
        },
        "to": [{"email": ADMIN_EMAIL}],
        "subject": "TREMORSHIELD test email",
        "textContent": "TREMORSHIELD Brevo email configuration is working.",
    }

    request = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "accept": "application/json",
            "api-key": BREVO_API_KEY,
            "content-type": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            if 200 <= response.status < 300:
                return {
                    "ok": True,
                    "message": f"Test email sent to {ADMIN_EMAIL} via Brevo HTTPS.",
                }
            details = response.read().decode("utf-8", errors="replace")
            raise HTTPException(502, f"Brevo HTTP {response.status}: {details}")
    except urllib.error.HTTPError as e:
        details = e.read().decode("utf-8", errors="replace")
        raise HTTPException(502, f"Brevo HTTP {e.code}: {details}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502, f"Brevo request failed: {type(e).__name__}: {e}")


# ---------------------------------------------------------------------------
# Admin endpoints — list/download session archives without relying on email.
# ---------------------------------------------------------------------------
@app.get("/admin/sessions")
def list_sessions(token: str = Header(..., alias="X-Admin-Token")):
    require_admin_token(token)
    zips = sorted(DATA_DIR.glob("*.zip"))
    return {"sessions": [z.name for z in zips]}


@app.get("/admin/download/{name}")
def download_session(name: str, token: str = Header(..., alias="X-Admin-Token")):
    require_admin_token(token)
    if Path(name).name != name:
        raise HTTPException(404, "not found")
    path = (DATA_DIR / name).resolve()
    if path.parent != DATA_DIR.resolve():
        raise HTTPException(404, "not found")
    if not path.exists() or path.suffix != ".zip":
        raise HTTPException(404, "not found")
    return FileResponse(path, filename=name)


@app.get("/admin/download_all")
def download_all(token: str = Header(..., alias="X-Admin-Token")):
    require_admin_token(token)
    buf_path = Path(tempfile.gettempdir()) / f"tremorshield_all_{uuid.uuid4().hex}.zip"
    with zipfile.ZipFile(buf_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for z in DATA_DIR.glob("*.zip"):
            zf.write(z, arcname=z.name)
    return FileResponse(
        buf_path,
        filename="tremorshield_all_sessions.zip",
        background=BackgroundTask(buf_path.unlink, missing_ok=True),
    )


# Serve the frontend last so /api and /admin and /ws take priority.
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
