"""A running service for the tests to talk to."""
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import server


class DeskCase(unittest.TestCase):
    """Starts the real server on a spare port with an empty log, and makes the same HTTP calls as the page."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.server = server.make_server(0, self.folder / "log.sqlite", self.folder / "card_latest.json", self.folder / "outbox")
        self.server.RequestHandlerClass.log_message = lambda *args: None
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.card = server.run_card({})

    def call(self, path, body=None, headers=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.url + path, data, headers or {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request) as reply:
                return reply.status, json.loads(reply.read())
        except urllib.error.HTTPError as err:
            with err:
                text = err.read()
            return err.code, json.loads(text) if err.headers.get_content_type() == "application/json" else text.decode()

    def draft(self, key):
        return next((m["body"] for m in self.card["messages"] if m["key"] == key), "")

    def decide(self, approver, role, decision="approve", key="master", **extra):
        return self.call("/api/decision", {
            "card_id": self.card["card_id"], "card_version": 1, "model_version": self.card["model_version"],
            "input_hash": self.card["input_hash"], "inputs": {}, "message_id": key, "draft_text": self.draft(key),
            "approver": approver, "role": role, "decision": decision, "edit_text": None, "channel": "", **extra})

    def refused(self, reply, reason):
        self.assertEqual(reply[0], 409, reply)
        self.assertIn(reason, reply[1]["refused"])

    def state(self, key="master"):
        rows = self.call("/api/log")[1]
        return next(m for m in server.run_card({}, rows=rows)["messages"] if m["key"] == key)["state"]
