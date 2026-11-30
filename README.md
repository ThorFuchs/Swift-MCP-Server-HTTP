# Swift-MCP-Server-HTTP

Streamable HTTP transport (`MCPHTTP`) and bearer authorization (`MCPHTTPAuthorization`) for
[Swift-MCP-Server](https://github.com/ThorFuchs/Swift-MCP-Server) (MCP 2026-07-28, macOS 27+, Swift 6.4),
plus the client side: `MCPHTTPClient` (Streamable HTTP for `MCPClient`) and
`MCPClientAuthorization` (OAuth 2.1 for clients, see [Docs/CLIENT_AUTHORIZATION.md](Docs/CLIENT_AUTHORIZATION.md)).

> **Status: pre-release (0.x).** Depends on the core's `main` branch until core 1.0.0.

## Conformance

`Scripts/conformance.sh` runs the official MCP referee (server leg, requirements 2026-07-28)
against `Tools/Conformance/SwiftFixture`. Latest local run (2026-11-10, upstream SwiftNIO 2.105.0):
**37/37 required scenarios passed**; the 3 pending core diagnostics passed; the 10 optional
Tasks diagnostics fail because Tasks is not supported (not scored).

`Scripts/client-conformance.sh` runs the client leg against the client fixture: 37 scenarios,
including 25 `auth/*` scenarios (discovery, client identity, code flow, `iss`, scopes, step-up,
`offline_access` and authorization server migration).

## Known issues

- The current SwiftNIO 2.105.2 pin contains [apple/swift-nio#3783](https://github.com/apple/swift-nio/pull/3783),
  whose macOS 27 TCP early-EOF behaviour is being reassessed upstream. The HTTP
  transport is being independently qualified with that exact change reverted in
  a disposable dependency checkout; no dependency downgrade or upstream mutation
  is used. See [H1.4](Docs/Release/H1.4_CONSERVATIVE_MACOS27.md). The SSE path uses
  a bounded response-start grace and write-side keepalives; JSON mode remains a
  one-shot response. Do not treat the H1.3 result against patched NIO as evidence
  for the conservative path.
- `swift-http-server` is pinned to a revision (pre-release dependency).

## Third-party directory listing

[![M8ven Score](https://m8ven.ai/badge/mcp/thorfuchs-swift-mcp-server-http-ztmm8c?v=05adb4b4f7e0aa9c82d6b34670d22057)](https://m8ven.ai/mcp/thorfuchs-swift-mcp-server-http-ztmm8c?s=readme)

This is a Swift SDK package, not a hosted MCP server. M8ven's third-party directory
score is not a security certification.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
