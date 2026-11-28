# A2.2d D1.2 — isolated B3 HTTP regression and physical identity witness

Status 2026-11-28: PREPARED; native HTTP execution NOT_RUN. Scope is
[Core PR #65](https://github.com/ThorFuchs/Swift-MCP-Server/pull/65),
not a final RC1 or HTTP release decision.

## Exact inputs and ownership

| Input | Identity |
| --- | --- |
| Core candidate | `fca6a5ff790b3683a7ee23e889286bf0dfb2a6d1` |
| Core tree | `791305759913a235aec493b1995ab52e13d2cc8f` |
| Integrated Core base | `415f62594e87a573ebea1f2bb701d5c24ad92cc1` |
| Frozen requirements blob | `b0c4f8560429e8f4b6c89833cc0b35405bc004ff` |
| B3 HTTP source | `c99b65a9ee7879187e6d67e9771b8daa30115502` |
| A2.2b.1 external receipt parent | `58f2ae212b781c57c5ba2a6a0334a518aae5fbd9` |
| Referee | `0.2.0-alpha.12` |
| Referee index.js SHA-256 | `b56fb575e61edaac83c2008af40a6a78b47815c4038a02a9b04cd336d38832a0` |

[Native Core full receipt](https://github.com/ThorFuchs/Swift-MCP-Server/issues/29#issuecomment-7238368292):
942 cumulative successful native Core executions, including the original
47 named tests per Debug/Release and the full 377 per mode.
[Normal CI 46166740638](https://github.com/ThorFuchs/Swift-MCP-Server/actions/runs/46166740638)
was in progress at authoring. Wait for Studio admission and avoid concurrent
heavy builds. This isolated branch is derived from the **accepted A2.2b.1**
diagnostic parent, not from the later in-progress A2.2b.2 branch. Neither
HTTP main nor Core main is changed. The B3 graph retains SwiftJSON 1.9.0,
SwiftNIO 2.105.2 and Swift-SQLite 1.2.0, and the other 28 pin records
remain untouched. Only the disposable Core dependency revision changes.

## Retained matrix

Reuse [A2.2b.1 qualification](CORE_A22B1_HTTP_REGRESSION.md) unchanged:
196 HTTP consumer cases (43 functions / 98 cases each mode), 180 exact
official referee scenarios (53 server / 37 client each mode), 82 zero
referee exits, 2 independent N3.2 wire proofs and 28 A2.2a admission cases.
Retain historical warning/skip policy (at most one Debug prompt SHOULD
warning and exact six skips); 1281 or 1282 SUCCESS, no FAILURE.
Keep all prior tests and guards, the published referee, and the original
B3 source unchanged. Preserve original dependency/source/binary identity
and fixture shutdown receipts.

## New independent physical HTTP catalog witness

One named public Swift test function per mode with the real
HTTPClientTransport over loopback TCP to a finite Python HTTP/1.1 peer.
No mock ClientTransport, no production server routing claim.
The peer is not an MCP authorization service and uses no credentials.
It reads actual request bodies, checks exact decoded names and cursors,
records all actual Mcp-Name and Mcp-Param-* header values (including
duplicates), and responds with finite JSON results tied to actual IDs.
The expected Mcp-Name sentinel is independently computed from UTF-8 using
Python base64, not the Swift header encoder.

A = composed café, bytes 63 61 66 c3 a9.
B = decomposed café, bytes 63 61 66 65 cc 81.
Both names are admitted by the frozen Tool.name schema; ASCII is a
recommendation, not a new requirement. No normalization.

13 ordered requests per mode: seven list and six call. Required call matrix:

| Call | Name | Actual expected Mcp-Param-* | Typed client outcome |
| --- | --- | --- | --- |
| initial-a | A | First: west | complete numeric |
| initial-b | B | Second: west | complete string |
| partial-b | B | Second: west | complete string |
| retired-b | B | absent | complete boolean |
| surviving-a | A | Fresh: west | complete numeric |
| invalid-a | A | Fresh: west | exact invalidResponse |

For every call the peer must receive the correctly encoded Mcp-Name
and exact body name; list requests must have no Mcp-Name or mirrored
parameter header. Six unique call verdicts, 13 distinct request IDs
and exact protocol/method headers. The peer intentionally serves the
scripted result even if header values differ so an incorrect header
cannot suppress the independent client output-schema witness. The audit
then rejects any such header difference.

Four rejection snapshots per mode: both names and reasons in stable
order (B then A) across forward/reversed listings; independent repair
of A keeps B; final complete refresh retires B. Require exact Swift
named start/pass, exact verdict and rejection receipts, no peer errors,
all responses sent, joined peer and zero process exit. No success inferred
from peer receipt alone. Retain raw peer rows including decoded JSON
source text, actual header arrays and response objects, Swift log,
overlay bytes/digest and process/decision JSON. Offered/sent response
does not alone prove delivery; the Swift assertions provide that leg.

This new witness establishes scoped actual HTTP header/identity behavior
only if natively green. It does not reproduce a native HTTP RED on the
old Core, qualify arbitrary server routing, resolve credential rotation,
extend authorization semantics or measure memory bounds. Existing Core
REDs remain the causal evidence.

## Acceptance matrix

- 45 zero command stages (40 retained + new selftest + two native probe
  stages and two integrity verifiers).
- 51 harness controls (43 retained + 8 identity controls).
- 13 integrity checkpoints, 14 identical eight-input hash maps,
  26 clean actual Core checkout identities (root and fixture).
- All 29 pin records match; only Core differs from B3. Existing three
  before/after lockfile pairs, original fixture digests and shutdown
  receipts retained.
- 196 consumer cases, 28 admission cases, 180 scenario receipts,
  82 referee exits, 2 N3.2 proofs, plus 26 physical identity HTTP
  requests (12 calls; 10 valid + 2 expected invalid output) and
  8 rejection receipts across two modes.
- Both temporary overlays removed before each integrity check. The
  four expected disposable manifest/lock changes are the only tracked
  or untracked source differences.
- Exact final outcome PASS_SCOPED_A22D_D12_HTTP_REGRESSION, exit 0,
  two PASS_A22D_HTTP_IDENTITY decisions. Review native archive, not
  merely the top-level verdict. release_gate remains NOT_EVALUATED.

## Authoring evidence

- Runner blob `91153c20c9a6d392d68a67911bb54e0d0662f080`.
  Exact anchored substitutions from `cadc0c80f709dee3bb94e5a18a57a90d360800c2`
  reverse to the original bytes. No retained gate was removed.
- Inventory checker `4065e218f388800333d30decc7f94079dfa9ebee` differs
  from `0c916a7b82eafd0f870586a22e736d2034964e71` only by Core SHA.
- Python peer `a93c7030f599b830446b0f22588f026cdc531fca` exactly matches
  local Git blob; 8/8 controls PASS (Python synthetic receipt/negative
  controls and actual 13-request loopback using urllib as test client).
  Not a native Swift transport test.
- Swift overlay `54591890fc3a6561e07f9ecc5670832628b8c08d` exactly
  matches local Swift 6.2.1 Linux x86_64 parser input. Swift language
  mode 6 typecheck with public API stand-ins PASS. Actual pinned SwiftPM
  SDK compilation on Swift 6.4.2 NOT_RUN.

## Native execution

On idle native ARM64 Studio, macOS >=27, Swift 6.4.2, Node v24.22.3,
npm 11.19.1, mounted Backup with enough space; confirm internal cache
headroom and coordinate all parallel Core/HTTP sessions.
Run the exact detached diagnostic checkout using

    export PATH="/opt/homebrew/opt/node@24/bin:$PATH"
    python3 -I Scripts/qualify-core-a22d-d12-http.py EXACT_RUNNER_SHA /absolute/evidence/path

Return core-a22d-d12-http-*.tar.gz. The local launcher verifies source
identity and syntax before execution. No merge or release decision.
D2–D6, A2.2b/c, A2.3, latest-base combined qualification and AMD64 remain
independent.
