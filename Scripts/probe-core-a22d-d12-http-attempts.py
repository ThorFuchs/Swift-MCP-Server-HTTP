#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Add attempt-level receipts to the immutable D1.2 physical HTTP witness."""
import base64
import importlib.util
import json
from pathlib import Path
import sys
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location(
    "baseline", Path(__file__).with_name("probe-core-a22d-d12-http.py"))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


class RecordingHandler(base.Handler):
    def do_POST(self):
        self.close_connection = True
        self.connection.settimeout(10)
        peer = self.server
        attempt = {
            "path": self.path, "request_version": self.request_version,
            "peer_port": self.client_address[1], "received_ns": time.monotonic_ns(),
            "content_length": self.headers.get_all("Content-Length", []),
            "connection": self.headers.get_all("Connection", []),
            "mcp_method": self.headers.get_all("Mcp-Method", []),
            "protocol": self.headers.get_all("MCP-Protocol-Version", []),
            "mcp_name": self.headers.get_all("Mcp-Name", []),
            "parameter_headers": sorted([[k.lower(), v] for k, v in self.headers.items()
                                         if k.lower().startswith("mcp-param-")]),
            "raw_body_base64": None, "raw_body": None, "observed": None,
            "expected": None, "accepted": False, "sent": False, "error": None,
        }
        with peer.lock:
            attempt["attempt"] = len(peer.attempts) + 1
            peer.attempts.append(attempt)
            if len(peer.rows) < len(base.STEPS):
                step = base.STEPS[len(peer.rows)]
                attempt["expected_at_arrival"] = {k: step[k] for k in ("label", "method", "params", "name", "headers")}
        try:
            lengths = attempt["content_length"]
            base.need(len(lengths) == 1, "missing or duplicate Content-Length")
            size = int(lengths[0])
            base.need(0 < size <= 65536, "bad request length")
            raw = self.rfile.read(size)
            attempt["raw_body_base64"] = base64.b64encode(raw).decode("ascii")
            attempt["body_bytes"] = len(raw)
            base.need(len(raw) == size, "short body")
            raw = raw.decode("utf-8", errors="strict")
            attempt["raw_body"] = raw
            req = json.loads(raw)
            attempt["observed"] = req
            with peer.lock:
                index = len(peer.rows)
                base.need(index < len(base.STEPS), "extra request")
                step = base.STEPS[index]
                attempt["expected"] = {k: step[k] for k in ("label", "method", "params", "name", "headers")}
                base.need(self.path == "/mcp", "unexpected route")
                base.need(isinstance(req, dict), "request is not an object")
                ident = req.get("id")
                base.need(type(ident) is int, "request ID is not an integer")
                base.need(ident not in peer.seen_ids, "duplicate request ID: " + str(ident))
                peer.seen_ids.add(ident)
                base.need(req.get("jsonrpc") == "2.0", "wrong JSON-RPC version")
                base.need(req.get("method") == step["method"],
                          "wrong method: expected " + step["method"] + ", observed " + repr(req.get("method")))
                base.check_body(raw, step)
                reply = {"jsonrpc": "2.0", "id": ident, "result": step["result"]}
                row = {k: attempt[k] for k in ("raw_body", "mcp_method", "protocol", "mcp_name", "parameter_headers")}
                row.update(label=step["label"], response=reply, sent=False)
                peer.rows.append(row)
                attempt["accepted"] = True
            # Preserve baseline behavior: mismatched headers remain evidence,
            # not a reason to suppress independent client schema validation.
            payload = json.dumps(reply, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(payload)
            self.wfile.flush()
            with peer.lock:
                row["sent"] = attempt["sent"] = True
                attempt["sent_ns"] = time.monotonic_ns()
        except Exception as exc:
            with peer.lock:
                attempt["error"] = type(exc).__name__ + ": " + str(exc)
                peer.errors.append(attempt["error"])
        finally:
            attempt["finished_ns"] = time.monotonic_ns()


class RecordingPeer(base.Peer):
    def __init__(self, out):
        self.out = out
        self.lock = threading.Lock()
        self.rows, self.errors, self.attempts = [], [], []
        self.seen_ids = set()
        ThreadingHTTPServer.__init__(self, ("127.0.0.1", 0), RecordingHandler)
        self.thread = threading.Thread(target=self.serve_forever, kwargs={"poll_interval": 0.05})

    def __exit__(self, *args):
        try:
            super().__exit__(*args)
        finally:
            base.put(self.out / "attempts.json", {"attempts": self.attempts,
                     "joined": not self.thread.is_alive(), "errors": self.errors})


def audit_attempts(out, rows):
    evidence = json.loads((out / "attempts.json").read_text())
    attempts = evidence["attempts"]
    base.need(evidence["joined"] and not evidence["errors"], "attempt errors or unjoined peer")
    base.need(len(attempts) == len(rows) == len(base.STEPS), "attempt inventory differs")
    for i, (a, row) in enumerate(zip(attempts, rows), 1):
        base.need(a["attempt"] == i and a["accepted"] and a["sent"] and a["error"] is None,
                  "unaccepted attempt")
        base.need(base64.b64decode(a["raw_body_base64"], validate=True) == row["raw_body"].encode("utf-8")
                  and a["raw_body"] == row["raw_body"] and a["observed"] == json.loads(row["raw_body"])
                  and a["expected"]["label"] == row["label"], "attempt body/step differs")
        base.need(all(a[k] == row[k] for k in ("mcp_method", "protocol", "mcp_name", "parameter_headers")),
                  "attempt headers differ from accepted row")
    return len(attempts)


def qualify(checkout, mode, out):
    # The original Swift overlay, native command, strict audit, result
    # and cleanup remain unchanged. Only substitute the recording peer.
    original_peer = base.Peer
    base.Peer = lambda: RecordingPeer(out)
    try:
        base.qualify(checkout, mode, out)
        receipt = json.loads((out / "peer.json").read_text())
        count = audit_attempts(out, receipt["requests"])
        base.put(out / "attempt-decision.json", {"outcome": "PASS_A22D_HTTP_ATTEMPTS", "attempts": count})
    finally:
        base.Peer = original_peer


class Controls(unittest.TestCase):
    def send(self, peer, step, ident, raw=None, headers=None):
        c = base.Controls()
        fields = {"Content-Type": "application/json", "Mcp-Method": step["method"],
                  "MCP-Protocol-Version": base.VERSION}
        if step["name"]:
            fields["Mcp-Name"] = step["name"][0]
        fields.update(step["headers"])
        fields.update(headers or {})
        data = c.body(step, ident).encode("utf-8") if raw is None else raw
        with urllib.request.urlopen(urllib.request.Request(peer.url, data=data, headers=fields), timeout=5) as reply:
            return json.load(reply)

    def run_peer(self, body):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            with RecordingPeer(out) as peer:
                body(peer)
            evidence = json.loads((out / "attempts.json").read_text())
            self.assertTrue(evidence["joined"])
            return peer, evidence

    def test_full_sequence(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            with RecordingPeer(out) as peer:
                for i, step in enumerate(base.STEPS, 1):
                    self.assertEqual(self.send(peer, step, i)["result"], step["result"])
            self.assertEqual(base.audit(base.Controls().fixture_log(), peer.rows, peer.errors)["requests"], 13)
            self.assertEqual(audit_attempts(out, peer.rows), 13)

    def test_duplicate_is_captured_and_not_admitted(self):
        def body(peer):
            self.send(peer, base.STEPS[0], 1)
            with self.assertRaises(OSError):
                self.send(peer, base.STEPS[0], 1)
        peer, e = self.run_peer(body)
        self.assertEqual(len(peer.rows), 1)
        a = e["attempts"][1]
        self.assertEqual(a["observed"]["id"], 1)
        self.assertEqual(a["expected"]["label"], "initial-a")
        self.assertIn("duplicate request ID", a["error"])
        self.assertFalse(a["accepted"])

    def test_wrong_method_retains_envelope(self):
        def body(peer):
            with self.assertRaises(OSError):
                self.send(peer, base.STEPS[1], 1)
        peer, e = self.run_peer(body)
        a = e["attempts"][0]
        self.assertEqual(peer.rows, [])
        self.assertEqual(a["observed"]["method"], "tools/call")
        self.assertEqual(a["expected"]["method"], "tools/list")
        self.assertIn("wrong method", a["error"])

    def test_invalid_utf8_preserves_bytes(self):
        def body(peer):
            with self.assertRaises(OSError):
                self.send(peer, base.STEPS[0], 1, raw=b"\xff")
        peer, e = self.run_peer(body)
        self.assertEqual(peer.rows, [])
        self.assertEqual(base64.b64decode(e["attempts"][0]["raw_body_base64"]), b"\xff")
        self.assertIn("UnicodeDecodeError", e["attempts"][0]["error"])

    def test_header_mismatch_not_hidden_by_response(self):
        def body(peer):
            for i, step in enumerate(base.STEPS, 1):
                self.send(peer, step, i, headers={"Mcp-Param-Wrong": "west"} if i == 2 else {})
        peer, e = self.run_peer(body)
        self.assertTrue(e["attempts"][1]["sent"])
        with self.assertRaises(RuntimeError):
            base.audit(base.Controls().fixture_log(), peer.rows, peer.errors)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        base.need(len(sys.argv) == 4, "usage: probe CHECKOUT debug|release OUTPUT")
        qualify(Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3]).resolve())
