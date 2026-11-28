#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Physical HTTP witness for the A2.2d D1.2 catalog identity fix."""
import base64
import copy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import unittest
import urllib.request

A, B = "caf\u00e9", "cafe\u0301"
VERSION = "2026-07-28"


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def put(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + "\n")


def tool(name, header, output="number", input_type="string"):
    return {"name": name,
            "inputSchema": {"type": "object", "properties": {
                "region": {"type": input_type, "x-mcp-header": header}}},
            "outputSchema": {"type": "object", "required": ["value"],
                             "properties": {"value": {"type": output}},
                             "additionalProperties": False}}


def listing(label, tools, cursor=None, next_cursor=None):
    result = {"resultType": "complete", "ttlMs": 0, "cacheScope": "private", "tools": tools}
    if next_cursor is not None:
        result["nextCursor"] = next_cursor
    return dict(label=label, method="tools/list",
                params={} if cursor is None else {"cursor": cursor},
                name=[], headers=[], result=result)


def call(label, name, header, value, verdict="complete"):
    # Independent expected encoding, not a call into the Swift SDK.
    encoded = "=?base64?" + base64.b64encode(name.encode("utf-8")).decode("ascii") + "?="
    return dict(label=label, method="tools/call",
                params={"name": name, "arguments": {"region": "west"}}, name=[encoded],
                headers=[] if header is None else [["mcp-param-" + header.lower(), "west"]],
                result={"resultType": "complete", "content": [{"type": "text", "text": "ok"}],
                        "structuredContent": {"value": value}}, verdict=verdict)


BAD_A = tool(A, "Invalid Header")
BAD_B = tool(B, "Second", input_type="number")
FRESH = tool(A, "Fresh")
STEPS = [
    listing("initial-list", [tool(A, "First"), tool(B, "Second", "string")]),
    call("initial-a", A, "First", 1),
    call("initial-b", B, "Second", "ok"),
    listing("partial-list", [FRESH], next_cursor="next"),
    call("partial-b", B, "Second", "still-listed"),
    listing("terminal-list", [], cursor="next"),
    call("retired-b", B, None, True),
    call("surviving-a", A, "Fresh", 1),
    call("invalid-a", A, "Fresh", "invalid", "invalidResponse"),
    listing("rejection-forward", [BAD_A, BAD_B]),
    listing("rejection-reverse", [BAD_B, BAD_A]),
    listing("repair", [FRESH], cursor="independent"),
    listing("retire-rejection", [FRESH]),
]
VERDICTS = [(s["label"], s["verdict"]) for s in STEPS if "verdict" in s]
REJECTIONS = [("forward", [list(B.encode()), list(A.encode())]),
              ("reverse", [list(B.encode()), list(A.encode())]),
              ("repair", [list(B.encode())]), ("retired", [])]


def check_body(raw, step):
    req = json.loads(raw)
    need(isinstance(req, dict) and req.get("jsonrpc") == "2.0"
         and req.get("method") == step["method"] and type(req.get("id")) is int,
         "wrong request envelope: " + step["label"])
    params = dict(req["params"])
    meta = params.pop("_meta")
    need(meta["io.modelcontextprotocol/protocolVersion"] == VERSION
         and params == step["params"], "wrong body parameters: " + step["label"])
    return req


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def do_POST(self):
        self.close_connection = True
        self.connection.settimeout(10)
        peer = self.server
        try:
            need(self.path == "/mcp", "unexpected route")
            size = int(self.headers.get("Content-Length", "0"))
            need(0 < size <= 65536, "bad request length")
            raw = self.rfile.read(size)
            need(len(raw) == size, "short body")
            raw = raw.decode("utf-8", errors="strict")
            with peer.lock:
                index = len(peer.rows)
                need(index < len(STEPS), "extra request")
                step = STEPS[index]
                # Validate identity and cursor from body first. Record actual
                # HTTP headers even when they differ: return the scripted
                # result so incorrect routing metadata cannot mask the
                # independent output-schema witness.
                req = check_body(raw, step)
                reply = {"jsonrpc": "2.0", "id": req["id"], "result": step["result"]}
                row = {"label": step["label"], "raw_body": raw,
                       "mcp_method": self.headers.get_all("Mcp-Method", []),
                       "protocol": self.headers.get_all("MCP-Protocol-Version", []),
                       "mcp_name": self.headers.get_all("Mcp-Name", []),
                       "parameter_headers": sorted([[k.lower(), v] for k, v in self.headers.items()
                                                    if k.lower().startswith("mcp-param-")]),
                       "response": reply, "sent": False}
                peer.rows.append(row)
            payload = json.dumps(reply, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(payload)
            self.wfile.flush()
            with peer.lock:
                row["sent"] = True
        except Exception as exc:
            with peer.lock:
                peer.errors.append(str(exc))


class Peer(ThreadingHTTPServer):
    daemon_threads = False
    block_on_close = True

    def __init__(self):
        self.lock = threading.Lock()
        self.rows, self.errors = [], []
        super().__init__(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.serve_forever, kwargs={"poll_interval": 0.05})

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server_port}/mcp"

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.shutdown()
        self.server_close()
        self.thread.join(timeout=5)
        need(not self.thread.is_alive(), "peer supervisor did not join")


def audit(log, rows, errors):
    need(not errors, "peer errors: " + str(errors))
    need(len(rows) == len(STEPS), "request inventory differs")
    ids = set()
    for row, step in zip(rows, STEPS):
        req = check_body(row["raw_body"], step)
        need(req["id"] not in ids, "duplicate request ID")
        ids.add(req["id"])
        need(row["label"] == step["label"] and row["sent"] is True
             and row["mcp_method"] == [step["method"]] and row["protocol"] == [VERSION]
             and row["mcp_name"] == step["name"] and row["parameter_headers"] == step["headers"]
             and row["response"] == {"jsonrpc": "2.0", "id": req["id"], "result": step["result"]},
             "physical header/response mismatch: " + step["label"])
    actual = re.findall(r"^A22D_HTTP_CALL case=([a-z-]+) verdict=([A-Za-z]+)\s*$", log, re.M)
    need(actual == VERDICTS, "missing, reordered or incorrect Swift call verdicts")
    raw = re.findall(r"^A22D_HTTP_REJECTIONS case=([a-z-]+) names_utf8=(\[[^\n]*\])\s*$", log, re.M)
    need([(label, json.loads(names)) for label, names in raw] == REJECTIONS, "wrong rejection identity receipts")
    counts = [int(n) for n in re.findall(r"Test run with (\d+) tests? in \d+ suites? passed", log)]
    need(counts == [1], "expected exactly one passing test function")
    need(len(re.findall(r"Test catalogIdentitySurvivesPhysicalHTTP\(\) started", log)) == 1
         and len(re.findall(r"Test catalogIdentitySurvivesPhysicalHTTP\(\) passed after", log)) == 1,
         "named test start/pass inventory differs")
    return {"requests": len(STEPS), "calls": len(VERDICTS), "rejection_receipts": len(REJECTIONS)}


def qualify(checkout, mode, out):
    need(mode in ("debug", "release"), "invalid mode")
    source = Path(__file__).resolve().parents[1] / "Tools/Diagnostics/A22DHTTPIdentityProbe.swift"
    overlay = checkout / "Tests/MCPHTTPClientTests/A22DHTTPIdentityProbe.swift"
    need(not overlay.exists(), "overlay would overwrite an existing test")
    out.mkdir(parents=True, exist_ok=False)
    original = source.read_bytes()
    (out / "overlay.swift").write_bytes(original)
    (out / "overlay.sha256").write_text(hashlib.sha256(original).hexdigest() + "\n")
    peer, rc = Peer(), None
    try:
        with peer:
            try:
                overlay.write_bytes(original)
                env = dict(os.environ, MCP_A22D_PROBE_URL=peer.url)
                args = ["swift", "test", "--force-resolved-versions", "--jobs", "2",
                        "-c", mode, "--filter", "A22DHTTPIdentityProbe"]
                with (out / "swift.log").open("wb") as f:
                    rc = subprocess.run(args, cwd=checkout, env=env, stdout=f,
                                        stderr=subprocess.STDOUT, check=False).returncode
                need(overlay.read_bytes() == original, "overlay bytes changed")
            finally:
                if overlay.exists():
                    overlay.unlink()
    finally:
        put(out / "process.json", {"exit": rc, "mode": mode})
        put(out / "peer.json", {"requests": peer.rows, "errors": peer.errors,
                                "joined": not peer.thread.is_alive()})
    need(rc == 0, "Swift identity probe failed; inspect raw peer and Swift receipts")
    count = audit((out / "swift.log").read_text(errors="replace"), peer.rows, peer.errors)
    put(out / "decision.json", {"outcome": "PASS_A22D_HTTP_IDENTITY", "mode": mode,
                               "peer_joined": True, **count})
    print("PASS_A22D_HTTP_IDENTITY", count, flush=True)


class Controls(unittest.TestCase):
    def fixture_log(self):
        lines = ["Test catalogIdentitySurvivesPhysicalHTTP() started."]
        lines += [f"A22D_HTTP_CALL case={label} verdict={v}" for label, v in VERDICTS]
        lines += [f"A22D_HTTP_REJECTIONS case={label} names_utf8={json.dumps(n)}" for label, n in REJECTIONS]
        lines += ["Test catalogIdentitySurvivesPhysicalHTTP() passed after 1 second.",
                  "Test run with 1 test in 1 suite passed"]
        return "\n".join(lines)

    def body(self, step, ident):
        return json.dumps({"jsonrpc": "2.0", "id": ident, "method": step["method"],
                           "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": VERSION},
                                      **step["params"]}}, ensure_ascii=False)

    def rows(self):
        return [{"label": s["label"], "raw_body": self.body(s, i),
                 "mcp_method": [s["method"]], "protocol": [VERSION],
                 "mcp_name": s["name"], "parameter_headers": s["headers"],
                 "response": {"jsonrpc": "2.0", "id": i, "result": s["result"]}, "sent": True}
                for i, s in enumerate(STEPS, 1)]

    def test_good(self):
        self.assertEqual(audit(self.fixture_log(), self.rows(), []),
                         {"requests": 13, "calls": 6, "rejection_receipts": 4})

    def test_wrong_header(self):
        rows = copy.deepcopy(self.rows())
        rows[4]["parameter_headers"] = [["mcp-param-fresh", "west"]]
        with self.assertRaises(RuntimeError):
            audit(self.fixture_log(), rows, [])

    def test_wrong_encoded_name(self):
        rows = copy.deepcopy(self.rows())
        rows[2]["mcp_name"] = rows[1]["mcp_name"]
        with self.assertRaises(RuntimeError):
            audit(self.fixture_log(), rows, [])

    def test_wrong_wire_name(self):
        rows = self.rows()
        rows[2]["raw_body"] = self.body(STEPS[1], 3)
        with self.assertRaises(RuntimeError):
            audit(self.fixture_log(), rows, [])

    def test_missing_or_duplicate_request(self):
        for rows in (self.rows()[:-1], self.rows() + self.rows()[:1]):
            with self.assertRaises(RuntimeError):
                audit(self.fixture_log(), rows, [])

    def test_wrong_verdict(self):
        with self.assertRaises(RuntimeError):
            audit(self.fixture_log().replace("case=invalid-a verdict=invalidResponse", "case=invalid-a verdict=complete"), self.rows(), [])

    def test_missing_rejection_or_peer_error(self):
        with self.assertRaises(RuntimeError):
            audit(self.fixture_log().replace("case=repair", "case=wrong"), self.rows(), [])
        with self.assertRaises(RuntimeError):
            audit(self.fixture_log(), self.rows(), ["unexpected"])

    def test_loopback(self):
        with Peer() as peer:
            for i, step in enumerate(STEPS, 1):
                headers = {"Content-Type": "application/json", "Mcp-Method": step["method"],
                           "MCP-Protocol-Version": VERSION}
                if step["name"]:
                    headers["Mcp-Name"] = step["name"][0]
                headers.update(step["headers"])
                request = urllib.request.Request(peer.url, data=self.body(step, i).encode("utf-8"), headers=headers)
                with urllib.request.urlopen(request, timeout=5) as response:
                    self.assertEqual(response.status, 200)
                    self.assertEqual(json.load(response), {"jsonrpc": "2.0", "id": i, "result": step["result"]})
        self.assertEqual(audit(self.fixture_log(), peer.rows, peer.errors)["requests"], 13)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        need(len(sys.argv) == 4, "usage: probe CHECKOUT debug|release OUTPUT")
        qualify(Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3]).resolve())
