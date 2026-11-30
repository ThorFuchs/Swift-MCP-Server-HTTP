# D1.2e.3.3 — exact mathematical JSON-RPC integer IDs

Status 2026-11-30: harness defect isolated; E3.2.1 adapter authored,
native HTTP rerun NOT_RUN. No Core or HTTP production defect is evidenced.

## Native E3.2 evidence

Archive `core-a22d-d12-http-e32-hk1ixjxi.tar.gz`, 131,791 bytes,
SHA-256 `8b8e6f9c869baa972ceee8d90d135dcc33f32ce908196e00911fed7a75d7f33d`.
The original four Debug test products and their E3.1 hashes were admitted
unchanged; no build occurred in E3.2. The native Swift Testing function
`catalogIdentitySurvivesPhysicalHTTP()` did start and execute, then
failed after 2.276 seconds with
`HTTPClientError.remoteConnectionClosed`. The process command returned
exit 1, not a 600-second witness timeout. It did remain alive in SwiftPM
post-test work for approximately 92 seconds; a 61-second sample showed
the SwiftPM parent in its run loop and package-manager/filesystem/SQLite
work. This is separate from the test failure, not evidence that the
Swift test never started.

The independent peer accepted nine requests (IDs 1..9). Its tenth
attempt preserved this exact raw JSON-RPC envelope:

    {"jsonrpc":"2.0","id":1e1,"method":"tools/list",...}

It rejected the request because the peer required Python
`type(id) is int`. The client received remoteConnectionClosed. There
were no peer receipts for later requests or rejection snapshots. Debug
only; Release NOT_RUN. All five integrity checkpoints passed, six source
blobs and sixteen input copies rehashed, eight before/after pairs identical,
29/29 pins in both workspaces, ten exact clean Core checkout receipts,
all four executable hash receipts unchanged. No production change.

## Why the request is valid

- Frozen MCP schema at Core candidate
  `fca6a5ff790b3683a7ee23e889286bf0dfb2a6d1`,
  `Reference/Protocol/schema/2026-07-28/schema.json`:
  `RequestId.type = [string, integer]`.
- Core `Sources/MCPProtocol/RequestID.swift` admits a JSONNumber when
  `number.isInteger`, i.e. exact mathematical integer.
- Pinned Swift-JSON 1.9.0
  `JSONNumber.swift` normalizes trailing decimal zeroes into a base-10
  exponent; `JSONWriter.swift` writes nonzero exponents in exponent form.
  Exact mathematical 10 is therefore canonically emitted as `1e1`.
- JSON Schema integer is mathematical, not Python's implementation
  distinction between `int` and `float`. Python default
  `json.loads("1e1")` produces float 10.0, so `type(id) is int`
  is an invalid peer-side test of this protocol contract.

This is a diagnostic harness defect, not a Core defect and not a
protocol violation. Do not change JSONNumber, RequestID, JSONWriter,
Core, HTTP transport, frozen schema or dependencies.

## E3.2.1 adapter

[New peer adapter](../Scripts/probe-core-a22d-d12-http-numbered.py),
blob `d36cb8a80c3368ec2e25384b714a00502a1c74d3`. It reuses the exact
original baseline fixtures, Attempt Recorder, strict header checks,
request-order/correlation, raw-body receipts, and response/schema audit.
A narrow JSON proxy converts bounded finite integral decimal spellings
to Python integers; fractional spellings remain floats and are rejected
by the original peer. Original raw body is retained, so the lexical
`1e1` witness remains independently inspectable. It does not relax
header, method, parameter, sequence, duplicate-ID or response assertions.
It does not change any production file or dependency.

Selftest locally on archived original source bytes: 7/7 PASS, including
the original duplicate-ID, wrong-method, invalid UTF-8 and header-mismatch
controls, full 13-request sequence with ID 10 emitted exactly as `1e1`,
and fractional ID 10.5 rejection. Python 3.9 grammar PASS. This is local
loopback authoring evidence, not native macOS/Swift HTTP proof.

The E3.2.1 launcher must pin this exact new runner commit and blob,
reuse the existing E3.2 workspace and four existing Debug executables,
and recheck all four executable hashes. It may update only the diagnostic
runner checkout after verifying the prior runner SHA/tree and clean state.
No clone, resolve, rebuild, release mode or cache cleanup. Run the exact
same Swift filter with `--skip-build`, original 600-second bound and
30-second HTTP exchange timeout. Require 13 accepted attempts, six tool
call verdicts, four rejection receipts, one named Swift pass, peer joined,
zero errors, exact raw `1e1` ID 10, and all existing integrity checks.
Return a diagnostic archive even on failure. Only after native Debug PASS
consider Release/full external qualification.

Core main `1b44c3c91d9f1ce128401e3ba2679555c11ab700`,
HTTP main `2cbedd510b15f510c24373ea45ca4fc9cf754cbe`, Core D1.2
candidate `fca6a5ff790b3683a7ee23e889286bf0dfb2a6d1` unchanged.
PR #65 remains draft. Normal CI attempt 1 still failed (Linux 377/377,
macOS cause unclassified). HOLD_MERGE; no dispatch, merge or tag.
