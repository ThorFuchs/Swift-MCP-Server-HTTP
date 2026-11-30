#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""E3.2.1 peer adapter: parse exact mathematical JSON integers correctly.

The frozen RequestId schema accepts JSON Schema integers. Swift-JSON 1.9.0
canonically writes ten as \`1e1\`; Python's default json.loads returns float
for that spelling. The peer must recognize bounded integral decimals as
integers while preserving fractional values as floats and the original
raw-body receipt.
"""
from decimal import Decimal
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from urllib.request import Request, urlopen

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


attempts = load("a22d_attempts_original", HERE / "probe-core-a22d-d12-http-attempts.py")
base = attempts.base
original_audit_attempts = attempts.audit_attempts
standard_json = json


class IntegerAwareJSON:
    """JSON module proxy for the local peer; only integral float tokens become bounded ints."""
    def loads(self, value, *args, **kwargs):
        if "parse_float" not in kwargs:
            def parse_float(token):
                number = Decimal(token)
                if number.is_finite() and number == number.to_integral_value() and abs(number) <= Decimal("1e18"):
                    return int(number)
                return float(token)
            kwargs["parse_float"] = parse_float
        return standard_json.loads(value, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(standard_json, name)


# The original peer and audit functions now share the schema-correct numeric parser.
exact_json = IntegerAwareJSON()
base.json = exact_json
attempts.json = exact_json


def audit_attempts(out, rows):
    count = original_audit_attempts(out, rows)
    evidence = standard_json.loads((out / "attempts.json").read_text())
    for i, (attempt, row) in enumerate(zip(evidence["attempts"], rows), 1):
        observed = exact_json.loads(row["raw_body"])
        if type(observed["id"]) is not int or observed["id"] != i:
            raise RuntimeError("normalized integer request ID receipt differs")
        if type(attempt["observed"]["id"]) is not int or attempt["observed"]["id"] != i:
            raise RuntimeError("attempt integer request ID receipt differs")
        if i == 10 and '"id":1e1' not in row["raw_body"]:
            raise RuntimeError("request 10 did not retain the observed exponent spelling")
    return count


attempts.audit_attempts = audit_attempts


class Controls(attempts.Controls):
    def send(self, peer, step, ident, raw=None, headers=None):
        c = base.Controls()
        fields = {"Content-Type": "application/json", "Mcp-Method": step["method"],
                  "MCP-Protocol-Version": base.VERSION}
        if step["name"]:
            fields["Mcp-Name"] = step["name"][0]
        fields.update(step["headers"])
        fields.update(headers or {})
        data = c.body(step, ident).encode("utf-8") if raw is None else (
            raw.encode("utf-8") if isinstance(raw, str) else raw
        )
        with urlopen(Request(peer.url, data=data, headers=fields), timeout=5) as reply:
            return standard_json.load(reply)

    def test_integer_exponent_request_id(self):
        raw = base.Controls().body(base.STEPS[9], 10).replace('"id": 10', '"id":1e1', 1)
        parsed = exact_json.loads(raw)
        self.assertIs(type(parsed["id"]), int)
        self.assertEqual(parsed["id"], 10)

    def test_fractional_request_id_is_not_integer(self):
        raw = base.Controls().body(base.STEPS[9], 10).replace('"id": 10', '"id":10.5', 1)
        parsed = exact_json.loads(raw)
        self.assertIs(type(parsed["id"]), float)
        with self.assertRaises(RuntimeError):
            base.check_body(raw, base.STEPS[9])

    def test_full_sequence(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            with attempts.RecordingPeer(out) as peer:
                for i, step in enumerate(base.STEPS, 1):
                    raw = base.Controls().body(step, i)
                    if i == 10:
                        raw = raw.replace('"id": 10', '"id":1e1', 1)
                    self.assertEqual(self.send(peer, step, i, raw=raw)["result"], step["result"])
            self.assertEqual(base.audit(base.Controls().fixture_log(), peer.rows, peer.errors)["requests"], 13)
            self.assertEqual(audit_attempts(out, peer.rows), 13)


RecordingPeer = attempts.RecordingPeer


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        raise SystemExit("Loaded by the E3.2.1 diagnostic launcher.")
