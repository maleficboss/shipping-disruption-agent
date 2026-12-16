"""server.py: serves the card page and the approval API on this computer only.

Run from the repo root:  python service/server.py     then open http://localhost:8000/web/
The calls are listed in docs/INTERFACES.md section 6. The page's own checks can be bypassed, so every rule is checked
again here, on a card the server works out itself from the inputs (card_cli.mjs, the same model and rules as the page).
"""
from __future__ import annotations

import argparse
import json
import subprocess
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import cache
from pathlib import Path
from urllib.parse import urlsplit

import outbox
from approval_log import ApprovalLog, Refused, lapsed, sha256

SERVICE = Path(__file__).resolve().parent
ROOT = SERVICE.parent
SHARED = ("web", "model", "data", "eval", "docs")  # the folders a browser may read: not .git, the log or the outbox
MAX_BODY = 100_000  # bytes


class BadRequest(Exception):
    """The request itself is wrong."""


def run_card(inputs: dict, **extra) -> dict:
    """The card for these inputs, from card_cli.mjs."""
    try:
        done = subprocess.run(["node", str(SERVICE / "card_cli.mjs")], input=json.dumps({"inputs": inputs, **extra}),
                              capture_output=True, encoding="utf-8", timeout=20)
    except FileNotFoundError:
        raise RuntimeError("Node.js isn't installed or isn't on the PATH; the service needs it to run the card model") from None
    if done.returncode:
        raise RuntimeError(f"card_cli.mjs failed: {done.stderr.strip()[-500:]}")
    card = json.loads(done.stdout)
    if "error" in card:
        raise BadRequest(card["error"])
    return card


@cache
def first_card() -> dict:
    """The worked example as version 1, for when the monitor hasn't issued a card yet."""
    card = run_card({})
    card.pop("messages")
    return {"schema": "card/1", "version": 1, "supersedes": None, "reason": "first card", **card}


class Desk:
    """The approval rules around the log. One object per server."""

    def __init__(self, log: ApprovalLog, latest: Path, outbox_folder: Path):
        self.log, self.latest, self.outbox_folder = log, latest, outbox_folder

    def current(self) -> dict:
        """The card that can be approved now: the monitor's latest, or the first card if it hasn't run."""
        if self.latest.exists():
            return json.loads(self.latest.read_text(encoding="utf-8"))
        return first_card()

    def check_current(self, conn, body: dict) -> tuple[dict, list[dict]]:
        """Refuses anything but the current card version. Returns that card and its log rows."""
        now = self.current()
        if (body.get("card_id"), body.get("card_version")) != (now["card_id"], now["version"]):
            raise Refused(f"Only the current card can be acted on: {now['card_id']} version {now['version']}.")
        rows = self.log.rows(conn)
        if lapsed(rows, now["card_id"], now["version"]):
            raise Refused(f"{now['card_id']} version {now['version']} has lapsed. Run service/monitor.py to issue the next version.")
        return now, [r for r in rows if (r["card_id"], r["card_version"]) == (now["card_id"], now["version"])]

    def decide(self, body: dict) -> dict:
        """Checks one decision against the rules and stores it. Returns the stored row."""
        with self.log.transaction() as conn:
            now, rows = self.check_current(conn, body)
            clock = self.log.clock(conn)
            card = run_card(body.get("inputs") or {}, rows=rows, now=clock, action=body)
            if any(body.get(k) != card[k] for k in ("card_id", "input_hash", "model_version")):
                raise Refused("The inputs don't give this card: the card ID, input hash or model version doesn't match.")
            if card["refused"]:
                raise Refused(card["refused"])
            message = next(m for m in card["messages"] if m["key"] == body["message_id"])
            text = body["edit_text"] if body["decision"] == "edit" else message["state"]["text"]
            return self.log.append(
                conn, card_id=card["card_id"], card_version=now["version"], model_version=card["model_version"],
                input_hash=card["input_hash"], message_id=message["key"], draft_hash=sha256(message["body"] if text is None else text),
                approver=" ".join(body["approver"].split()), role=body["role"], decision=body["decision"],
                edit_text=body["edit_text"] if body["decision"] == "edit" else None, channel=message["channel"],
                ack=(body.get("note") or None) if body["decision"].startswith("master_") else None)

    def send(self, body: dict) -> dict:
        """Releases one approved message to the outbox folder. Returns the stored row."""
        with self.log.transaction() as conn:
            now, rows = self.check_current(conn, body)
            card = run_card(now["inputs"], rows=rows, now=self.log.clock(conn), release=body.get("message_id"))
            if card["card_id"] != now["card_id"]:
                raise Refused("The current card's inputs don't give its card ID, so nothing can be released.")
            return outbox.release(self.log, conn, self.outbox_folder, now["version"], card, body.get("message_id"), rows)

    def move_clock(self, body: dict) -> dict:
        """Moves the replay clock forward. Passing the deadline with no voyage instruction released is logged in the same step."""
        with self.log.transaction() as conn:
            try:
                time = self.log.set_clock(conn, body.get("replay_time"))
            except ValueError as err:
                raise Refused(str(err)) from None
            self.log.note_missed_deadline(conn, self.current())
            return {"replay_time": time}


class Handler(SimpleHTTPRequestHandler):
    desk: Desk
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    # ---------- API ----------
    def get_api(self, path: str):
        log = self.desk.log
        if path == "/api/health":
            return {"ok": True, "log_rows": len(log.rows())}
        if path == "/api/clock":
            return {"replay_time": log.clock()}
        if path == "/api/log":
            return log.rows()
        if path == "/api/log/verify":
            return log.verify()
        if path == "/api/card/latest":
            return self.desk.current()
        return None

    def post_api(self, path: str, body: dict):
        if path == "/api/decision":
            return self.desk.decide(body)
        if path == "/api/send":
            return self.desk.send(body)
        if path == "/api/clock":
            return self.desk.move_clock(body)
        return None

    def answer(self, work):
        """Runs one API call and sends its result, or the reason it failed, as JSON."""
        try:
            result = work()
            status = 200 if result is not None else 404
            result = result if result is not None else {"error": "no such call"}
        except Refused as err:
            status, result = 409, {"refused": str(err)}
        except BadRequest as err:
            status, result = 400, {"error": str(err)}
        except Exception as err:  # the page must be told that nothing was recorded
            self.log_error("%s", err)
            status, result = 500, {"error": str(err)}
        data = json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def read_body(self) -> dict:
        # Asking for JSON also stops other web pages: a browser won't let them send it here without our permission.
        if self.headers.get_content_type() != "application/json":
            raise BadRequest("send JSON, with Content-Type: application/json")
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= MAX_BODY:
            raise BadRequest(f"the body must be 1 to {MAX_BODY} bytes")
        try:
            body = json.loads(self.rfile.read(size))
        except ValueError:
            raise BadRequest("the body isn't valid JSON") from None
        if not isinstance(body, dict):
            raise BadRequest("the body must be a JSON object")
        return body

    # ---------- requests ----------
    def local(self) -> bool:
        """True if the browser asked for this computer by name, so a hostile site can't point its own name at it."""
        if urlsplit("//" + (self.headers.get("Host") or "")).hostname in ("localhost", "127.0.0.1"):
            return True
        self.send_error(403, "This service answers only on localhost")
        return False

    def do_GET(self):
        path = urlsplit(self.path).path
        if not self.local():
            return
        if path.startswith("/api/"):
            self.answer(lambda: self.get_api(path))
        elif path == "/":
            self.send_response(302)
            self.send_header("Location", "/web/")
            self.end_headers()
        else:
            super().do_GET()

    def do_POST(self):
        if self.local():
            self.answer(lambda: self.post_api(urlsplit(self.path).path, self.read_body()))

    def send_head(self):
        target = Path(self.translate_path(self.path)).resolve()
        parts = target.relative_to(ROOT).parts if target.is_relative_to(ROOT) else ()
        if not parts or parts[0] not in SHARED or any(p.startswith(".") for p in parts):
            self.send_error(404, "Not found")
            return None
        return super().send_head()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_request(self, code="-", size="-"):
        if self.command == "POST":  # keep the terminal readable: only decisions, not every file and check
            super().log_request(code, size)


def make_server(port: int = 8000, db: Path = SERVICE / "approvals.sqlite", latest: Path = ROOT / "data/out/card_latest.json",
                outbox_folder: Path = SERVICE / "outbox") -> ThreadingHTTPServer:
    desk = Desk(ApprovalLog(db), latest, outbox_folder)
    return ThreadingHTTPServer(("127.0.0.1", port), type("DeskHandler", (Handler,), {"desk": desk}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Card page and approval service, on this computer only")
    parser.add_argument("--port", type=int, default=8000)
    server = make_server(parser.parse_args().port)
    print(f"Open http://localhost:{server.server_address[1]}/web/   (Ctrl+C stops the service)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. The log is kept in service/approvals.sqlite.")
