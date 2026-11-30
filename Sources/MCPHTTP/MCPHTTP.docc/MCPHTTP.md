# ``MCPHTTP``

Serve modern MCP POST requests through a bounded, caller-owned HTTP/TLS listener.

``HTTPTransport`` consumes raw bounded bytes and uses the original server admission
account/generation for JSON responses or request-scoped SSE. ``HTTPAccessPolicy``
connects verified resource-server authority. ``AuthorityPolicy`` checks actual bind
context, Host and Origin. ``ToolHeaderMapping`` validates permitted nested declarations
and exact scalar body mirrors. GET and DELETE on the MCP endpoint return 405.

Construction owns no listener. Run owns accepted connections, producer tasks and
acknowledged writers. Shutdown stops this listener and drains its own streams;
parent cancellation joins accepted handlers. Connection, header, body, work and I/O
ceilings remain independent. There are no legacy sessions, GET streams or replay logs.

For SSE responses, a bounded first-frame grace preserves fast HTTP error statuses.
If a provider remains silent, the server opens the SSE response and writes an
immediate keepalive; a failed write then fails the mailbox and cancels/joins the
request producer without relying on Darwin early-EOF selector events. The
`subscriptions/listen` method always uses SSE. JSON mode remains a one-shot
response and does not expose stream-close cancellation.

The current SwiftNIO 2.105.2 pin still contains upstream
[PR #3783](https://github.com/apple/swift-nio/pull/3783). H1.4 tests this
transport strategy against the exact 2.105.2 checkout with only that PR
reverted in a disposable local dependency workspace. The official pin is
unchanged pending an upstream release containing the revert; no public
no-patch release qualification is claimed yet. The native consumer exercises TLS,
Host rejection, injected authorization and joined shutdown through this actual API.

## Topics

### Transport and policy
- ``HTTPTransport``
- ``HTTPAccessPolicy``
- ``AuthorityPolicy``
- ``HTTPAdmission``
- ``ToolHeaderMapping``
