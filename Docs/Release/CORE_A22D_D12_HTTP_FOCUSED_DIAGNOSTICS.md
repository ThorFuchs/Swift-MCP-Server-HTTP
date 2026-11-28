# D1.2e.1 — focused HTTP attempt diagnostics

Status 2026-11-28: PREPARED; native focused execution NOT_RUN.
Original full runner `c650951b4224b90388379907aa4e81ef6e714398`,
tree `7dfe9385f3619d85fbfbeb41d63b8d5ae2bb6efe` remains immutable.
[Prior partial return receipt](https://github.com/ThorFuchs/Swift-MCP-Server/pull/65#issuecomment-7244142718)
binds archive `core-a22d-d12-http-3jq6l8ez.tar.gz`, SHA-256
`28c31f9524cdb03e2ae6eda74aaac7d3e16fc2557099c443cd32abb741980a4c`.
Reopened original archive: IDs 1..9 accepted, six actual tool-call
header/verdict pairs correct; peer rejected next envelope before it
recorded its raw body; remoteConnectionClosed, Debug test failed.
No rejection snapshot or Release identity proof. No root-cause claim.

## Immutable scope

Core `fca6a5ff790b3683a7ee23e889286bf0dfb2a6d1`,
tree `791305759913a235aec493b1995ab52e13d2cc8f`, unchanged.
B3 HTTP `c99b65a9ee7879187e6d67e9771b8daa30115502`.
Preserve original 29 pins with sole disposable Core revision change.
The original 13-step script, Swift overlay (blob
`54591890fc3a6561e07f9ecc5670832628b8c08d`), typed assertions,
timeout and baseline audit remain byte-identical. No production,
dependency, transport or main changes.

## Evidence mechanism

New attempt recorder `Scripts/probe-core-a22d-d12-http-attempts.py`,
blob `0a8943ceabdf47d8fe14e56e76c76b6260d361ec`.
For each POST dispatched to the loopback handler, append an attempt
before validation; record request path/version, peer port, monotonic
arrival/finish/send markers, Content-Length/Connection and actual
MCP header arrays. Preserve bounded raw body bytes in base64 before
UTF-8/JSON/envelope checks, decoded body/envelope if valid, expected
step at arrival and at admission, acceptance, response-send and
exception category/reason. Invalid/oversize declared lengths are
recorded but not read; capture does not cover HTTP parser failures
before do_POST, or guarantee a receipt after hard process termination.
Synthetic loopback only, no authorization headers or credentials.

Duplicate numeric request IDs explicitly rejected; method/version/
parameter checks remain strict. No retry or fallback accepted as
success. On rejected body continue baseline behavior: close connection,
do not advance script. Wrong routing headers on admitted body still
receive scripted response for independent schema validation, but fail
unchanged baseline audit. On successful native run cross-check every
attempt against the original accepted request row including raw bytes
and headers. Peer joins before attempts.json is written; original
peer.json, process.json, Swift log and overlay receipts retained.

Local exact new recorder Python syntax PASS and 5/5 socket controls
using a reconstructed baseline stand-in built from the nine original
archived steps and four fetched fixture definitions. Positive 13-step
path, duplicate ID, wrong method, invalid UTF-8, and header mismatch.
Stand-in omits original Swift log audit, so this is not the complete
baseline selftest or SDK compilation. The exact original 8 controls
and new 5 controls run on native host before Swift execution.

## Focused runner and acceptance

`Scripts/qualify-core-a22d-d12-http-focused.py`, blob
`54a3d148b62db12ddd6ef293b19d8f0bc47cb831`, local syntax PASS.
Use detached immutable B3, reuse original seed/verify and source-status
helpers. Resolve root and fixture, run unchanged real Swift overlay in
Debug then Release, each with separate Python peer. A nonzero witness
exit does not suppress the second mode if integrity remains valid; no
automatic retries. Infrastructure/timeout/integrity failure stops
the runner; missing evidence remains missing. Both modes preserve
actual exit/log and attempts, 3 integrity checkpoints, 6 actual Core
checkout SHA/tree/clean records, 4 eight-input hash maps and 16 archived
input copies independently hash-checkable. Archive 6 source blobs,
12 command stages (13 harness test functions across 2 selftest stages),
raw logs, dependency/source receipts. Full external gate is explicitly
NOT_EVALUATED. Node/referee not run in focused mode.

Require exact original 13 accepted requests / 13 total attempts,
six call verdicts (5 complete/1 expected invalidResponse), four
rejection snapshots, one named passing Swift test, joined peer, zero
errors per mode. Both mode receipts and all integrity checks are
required for PASS_SCOPED_A22D_D12_HTTP_FOCUSED. Otherwise review actual
captured rejected envelope, duplicates or mismatch; no production
edit based on speculation. Preserve original partial evidence.
Then, if appropriate, integrate the recorder into a full runner and
repeat the 45-stage external gate with any added controls counted.

Separate Core normal CI 46166740638 remains failure, Linux 377/377
qualified exact tree, macOS test step stale/in_progress with raw log
BlobNotFound even after completion. Cause unclassified; inspect
local runner diagnostics before rerun. Optimized CI and merge remain
HOLD. No actual native focused result or RC1 GO.
