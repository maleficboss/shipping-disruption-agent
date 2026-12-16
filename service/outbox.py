"""outbox.py: the last gate. It writes a fully approved message to service/outbox/ and logs it. It sends nothing."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from approval_log import ApprovalLog, Refused, sha256

RESULT = "written to outbox (MVP sends nothing)"


def release(log: ApprovalLog, conn: sqlite3.Connection, folder: Path, version: int, card: dict, message_id: str, rows: list[dict]) -> dict:
    """Releases one message of the current card and returns its log row.

    card: from card_cli.mjs, whose "refused" says what the approval rules think. rows: the log rows of this card version.
    Two more checks belong here: the log itself must be whole, and each approval must be for this exact text.
    """
    chain = log.verify(conn)
    if not chain["ok"]:
        raise Refused(f"The approval log is broken at row {chain['broken_at']}, so nothing can be released until a person has looked into it.")
    if card["refused"]:
        raise Refused(card["refused"])
    message = next(m for m in card["messages"] if m["key"] == message_id)
    edited = message["state"]["text"]
    text = message["body"] if edited is None else edited
    draft_hash = sha256(text)
    approvals = []
    for row in rows:  # an edit or a rejection clears the approvals before it
        if row["message_id"] == message_id:
            approvals = [*approvals, row] if row["decision"] == "approve" else []
    if any(row["draft_hash"] != draft_hash for row in approvals):
        raise Refused("The approvals are for a different text from the one about to be released. Approve it again.")

    stored = log.append(conn, card_id=card["card_id"], card_version=version, model_version=card["model_version"], input_hash=card["input_hash"],
                        message_id=message_id, draft_hash=draft_hash, approver="outbox", role="system", decision="sent",
                        channel=message["channel"], send_result=RESULT)
    # One folder per card version, so a later version with the same card ID never overwrites an earlier release.
    target = folder / f"{card['card_id']}_v{version}"
    target.mkdir(parents=True, exist_ok=True)
    (target / f"{message_id}.txt").write_bytes(text.encode("utf-8"))
    short = message.get("short") if edited is None else None  # an edited instruction no longer matches its short version
    if short:
        (target / f"{message_id}_inmarsat_c.txt").write_bytes(short.encode("ascii"))
    details = {
        "schema": "outbox/1", "card_id": card["card_id"], "card_version": version, "model_version": card["model_version"],
        "input_hash": card["input_hash"], "message_id": message_id, "title": message["title"], "to": message["to"], "channel": message["channel"],
        "draft_hash": draft_hash, "short_version": f"{message_id}_inmarsat_c.txt" if short else None,
        "approvals": [{k: a[k] for k in ("seq", "approver", "role", "utc_time", "replay_time")} for a in approvals],
        "released": {k: stored[k] for k in ("seq", "utc_time", "replay_time")}, "send_result": RESULT,
    }
    (target / f"{message_id}.json").write_bytes((json.dumps(details, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return stored
