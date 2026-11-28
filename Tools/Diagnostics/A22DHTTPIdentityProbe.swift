// SPDX-License-Identifier: Apache-2.0
import Foundation
import Testing
import JSON
import MCPClient
import MCPHTTPClient
import MCPProtocol

// Diagnostic-only overlay. Use the public Client and real HTTP transport,
// not a mocked exchange or the server's own routing implementation.
@Suite(.serialized) struct A22DHTTPIdentityProbe {
    @Test func catalogIdentitySurvivesPhysicalHTTP() async throws {
        let endpoint = try #require(ProcessInfo.processInfo.environment["MCP_A22D_PROBE_URL"])
        let url = try #require(URL(string: endpoint))
        let client = Client(transport: HTTPClientTransport(endpoint: url, timeout: .seconds(30)))
        let a = "caf\u{00E9}", b = "cafe\u{0301}"
        #expect(a == b)
        #expect(ScalarText(a) != ScalarText(b))
        let arguments = try WireCodec.parse(Array(#"{"region":"west"}"#.utf8), limits: .balanced).result

        func call(_ label: String, _ name: String, _ expected: String, invalid: Bool = false) async {
            let outcome: String
            do {
                let result = try await client.callTool(name, arguments: arguments)
                #expect(result.text == "ok")
                let expectedValue = try WireCodec.parse(Array(expected.utf8), limits: .balanced).result
                #expect(result.structuredContent?.objectValue?["value"] == expectedValue)
                outcome = "complete"
            } catch ClientError.invalidResponse(let reason) {
                #expect(reason == "structuredContent of \(name) does not match its outputSchema")
                outcome = "invalidResponse"
            } catch {
                Issue.record("unexpected error in \(label): \(error)")
                outcome = "unexpected"
            }
            #expect(outcome == (invalid ? "invalidResponse" : "complete"))
            print("A22D_HTTP_CALL case=\(label) verdict=\(outcome)")
        }

        let initial = try await client.listTools()
        #expect(initial.items.map { ScalarText($0.name) } == [ScalarText(a), ScalarText(b)])
        #expect(initial.nextCursor == nil)
        await call("initial-a", a, "1")
        await call("initial-b", b, #""ok""#)
        let head = try await client.listTools()
        #expect(head.items.map { ScalarText($0.name) } == [ScalarText(a)])
        #expect(head.nextCursor == "next")
        await call("partial-b", b, #""still-listed""#)
        let tail = try await client.listTools(cursor: "next")
        #expect(tail.items.isEmpty && tail.nextCursor == nil)
        await call("retired-b", b, "true")
        await call("surviving-a", a, "1")
        await call("invalid-a", a, #""invalid""#, invalid: true)

        // Both invalid definitions are independently diagnosed; ordering must
        // survive reversing the server list. Repair A without retiring B.
        for label in ["forward", "reverse"] {
            #expect(try await client.listTools().items.isEmpty)
            let rejected = await client.rejectedTools
            #expect(rejected.map { ScalarText($0.name) } == [ScalarText(b), ScalarText(a)])
            #expect(rejected.map(\.reason) == ["x-mcp-header on a non-primitive property", "x-mcp-header is not an HTTP token"])
            print("A22D_HTTP_REJECTIONS case=\(label) names_utf8=\(rejected.map { Array($0.name.utf8) })")
        }
        let repair = try await client.listTools(cursor: "independent")
        #expect(repair.items.map { ScalarText($0.name) } == [ScalarText(a)])
        let remaining = await client.rejectedTools
        #expect(remaining.map { ScalarText($0.name) } == [ScalarText(b)])
        #expect(remaining.first?.reason == "x-mcp-header on a non-primitive property")
        print("A22D_HTTP_REJECTIONS case=repair names_utf8=\(remaining.map { Array($0.name.utf8) })")
        let complete = try await client.listTools()
        #expect(complete.items.map { ScalarText($0.name) } == [ScalarText(a)])
        #expect(await client.rejectedTools.isEmpty)
        print("A22D_HTTP_REJECTIONS case=retired names_utf8=\((await client.rejectedTools).map { Array($0.name.utf8) })")
    }
}
