# A2.2b.2 — external HTTP regression for Core PR #64

Status: PREPARED; native execution NOT_RUN. Reuse the accepted
[A2.2b.1 contract and native receipt](CORE_A22B1_HTTP_REGRESSION.md).
The exact same isolated B3 HTTP source, official referee, independent
N3.2 wire probes and fourteen-case A2.2a admission overlay are used.
Only the Core revision in the disposable manifests and locks changes.

| Identity | Value |
| --- | --- |
| Core candidate | `d3a0bdcceaca43dd7dc8d05762524928b3293ee4` |
| Core tree | `0e48f0d522a45115f7acfa6b38c45d0742ffa082` |
| Integrated Core base | `415f62594e87a573ebea1f2bb701d5c24ad92cc1` |
| B3 HTTP source | `c99b65a9ee7879187e6d67e9771b8daa30115502` |
| Previous diagnostic parent | `58f2ae212b781c57c5ba2a6a0334a518aae5fbd9` |
| Frozen required inventory | `b0c4f8560429e8f4b6c89833cc0b35405bc004ff` |
| Referee version | 0.2.0-alpha.12 |
| Referee index.js SHA-256 | `b56fb575e61edaac83c2008af40a6a78b47815c4038a02a9b04cd336d38832a0` |

[Core PR #64](https://github.com/ThorFuchs/Swift-MCP-Server/pull/64)
and [native GREEN receipt](https://github.com/ThorFuchs/Swift-MCP-Server/issues/29#issuecomment-7230278779).
This regression does not assert HTTP caller-owned delivery or physical
SSE cancellation/cleanup; the only shipping Core production change in
A2.2b.2 is StdioClientTransport.swift. A2.2b.5 remains a separate gate.

New runner blob `0d717b8656b26950d80fe703e269e344fc3767a3`,
new inventory checker `e3e489dfea441dd26a61919cb92166844fb583fd`.
Fetched contents compared with authored text; reversing exact anchored
Core SHA/tree, checker path and receipt/prefix/name substitutions
reconstructs previous accepted runner/checker byte-for-byte.
Historical sources and receipts unchanged. No new native execution or
local Python control execution claimed at preparation.

Acceptance: 40 zero command stages, 43 harness controls, 196 HTTP
consumer cases (43 functions / 98 cases per mode), 28 admission cases,
180 exact scenario records, 82 zero referee exits, 2 independent N3.2
wire receipts, four native server join markers. Expected 1281 or 1282
official SUCCESS, zero FAILURE, at most original Debug prompt SHOULD
warning and exactly six historical skips. No new warning category.
Keep 29 pinned dependencies, 11 graph/status checks and 22 actual Core
SHA/tree/clean checkout records, 12 identical eight-input hash maps,
three lock pairs and exact archived overlay bytes. Original historical
warning and skip identities are retained, not scored as success.
SwiftJSON 1.9.0 remains intentionally frozen in B3.

Run only after normal and optimized Core CI and other Studio-heavy
work are complete, on macOS ARM64 >=27, Swift 6.4.2, Node 24.22.3,
npm 11.19.1. Check mounted Backup volume and available space plus
internal cache headroom. Clone this diagnostic repository into a fresh
workspace, detach at exact runner revision, check clean status and
source blobs. Syntax check the two new Python files, then execute:

    export PATH="/opt/homebrew/opt/node@24/bin:$PATH"
    python3 -I Scripts/qualify-core-a22b2-http.py EXACT_RUNNER_SHA /absolute/evidence/path

The runner runs all original controls and preserves evidence on ordinary
failure. Expected archive core-a22b2-http-*.tar.gz, outcome
PASS_SCOPED_A22B2_HTTP_REGRESSION; release_gate NOT_EVALUATED.
Review original return archive before accepting. No change to either
main, no new dependencies, workflow changes, tag or release decision.


## Native external regression acceptance — 2026-11-28 CET

Original maintainer archive `core-a22b2-http-67u9qp9_.tar.gz`,
294,808 bytes, SHA-256
`9d392879bd473fee09244fd91583b138408148ef68e0bd4eec414064e6bb4f98`.
Read directly without extracting or executing archive members: 859 unique
members, 542 regular files. Native Darwin arm64/macOS 27.3, Apple Swift
6.4.2, Node 24.22.3, npm 11.19.1. Provenance identifies exact runner
`f54ec48d182edd355b5715083d0278e8f36a42a3`, B3 HTTP `c99b65a9ee7879187e6d67e9771b8daa30115502`, Core
`d3a0bdcceaca43dd7dc8d05762524928b3293ee4` with qualified tree
`0e48f0d522a45115f7acfa6b38c45d0742ffa082`. Runner and Core tree
identities independently matched against GitHub. All 40 stage exits
zero, runner exit 0, outcome PASS_SCOPED_A22B2_HTTP_REGRESSION,
release_gate NOT_EVALUATED.

Independently reopened accepted A2.2b.1 archive
`core-a22b1-http-fdle_dql.tar.gz` (SHA-256
`85ebc483851f19f6a471c2f26ba17ff52c1ea1d1f91abcb9f506716e2c488613`).
Compared raw checks.json inventory and every (leg, scenario, check ID,
name, status) multiset: exactly identical across all 180 scenarios,
no missing or unexpected scenario. All warning/skip IDs, names and
messages identical. 53 server scenarios per mode (37 required, 10 Tasks,
3 Skills, 3 pending diagnostics); 37 client per mode (32 required,
5 supplements). Debug server 241 SUCCESS / 1 WARNING / 1 SKIPPED;
Release server 242 SUCCESS / 1 SKIPPED; each client 399 SUCCESS /
378 INFO / 2 SKIPPED. Total 1,281 SUCCESS, 756 INFO, one historical
WARNING, six historical SKIPPED, zero FAILURE. All 82 referee process
exits zero. The historical Debug prompt list-changed SHOULD warning
and the old Tasks notification and legacy initialization skips are
not counted as successes or newly waived. Pending diagnostics and
extensions remain distinct from required scenarios.

18 Python receipt controls + 12 Node wire controls + 7 inventory
controls + 6 admission controls = 43. Both raw consumer logs have
three successful bundle summaries 3+7+33, exact same 43 passing
function inventory as A2.2b.1, seven parameterized functions
(2+2+9+33+3+4+9 cases), hence 98 cases per mode, 196 total.
Both admission legs have all 14 exact verdict/callback markers,
identical actual peer request/offered-frame records to predecessor,
peer joined and no errors, zero process exit, 28 cases total.
Both archived overlay bytes match predecessor and SHA-256 receipts
(72862b634f36d4e204b533d66cb42995c509b40f1023d4808ed4225ab05e814b).
Offered frames are not independent proof every frame reached the
receiver.

Independently checked both N3.2 receipts: prompt ACK/event ID 13,
tool ACK/event ID 14, exact filters, add exactly test_dynamic_prompt
and test_dynamic_tool with other catalog unchanged, two streams closed,
post-close listings and zero fixture exit. Four fixture stderr
shutdown receipts (official server and N3.2, both modes) report
started=2 joined=2 active=0. Diagnostic mutation times from wire
receipts: Debug 5115.158 / 5210.486 ms, Release 470.649 / 475.623 ms;
not a performance benchmark. Historical Debug referee warning remains
consistent with prior opening-window limitation.

All 29 pin records compared to predecessor: only swift-mcp-server
changes. Root/fixture before/resolved/after maps match exact expected
pins; three lock pairs byte-identical and independently SHA-256
rehashed against archived input map. Twelve eight-input hash maps
identical, eleven status records exactly the four expected disposable
manifest/lock edits, eleven pairs of actual Core clean SHA/tree receipts
(22 records) match candidate. No new warning category versus accepted
predecessor in inspected logs (8 existing unused swift-service-lifecycle
diagnostics, 8 unnecessary-try/effect marker lines, 74 Node DEP0190
notices). Runtime referee/binary provenance is based on native runner
receipts; binary bytes and original referee bundle not archived, not
independently rehashed here.

**External gate PASS.** This is a scoped regression, not general HTTP
ownership, provider teardown, aggregate resource bound, AMD64 or final
release proof. No source/pin change on either production main.
