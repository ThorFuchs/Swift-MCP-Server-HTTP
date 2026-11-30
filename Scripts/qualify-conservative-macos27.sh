#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# H1.4: prove HTTP SSE cancellation without SwiftNIO PR #3783.
set -euo pipefail
umask 077

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PARENT="${1:?usage: qualify-conservative-macos27.sh EVIDENCE_PARENT EXPECTED_HTTP_SHA}"
EXPECTED_HTTP_SHA="${2:?expected HTTP commit SHA required}"
REVERT_COMMIT="a7d4e6b50c9be24d3a55f1a50e6e52bfc1d683d5"
NIO_TAG_SHA="b003027fc38b649a43e9aad77c3d4e4a2c5b6997"
NIO_VERSION="2.105.2"
CASES=(
  nativeHTTPPeerDisconnectCancelsWithoutProviderCompletion
  nativeHTTPRepeatedFINReleasesOwnersAndRecovers
  nativeTLSPeerProcessExitCancelsBeforeResponseHead
  nativeHTTPSSEQuietStreamDisconnectCancelsSubscription
  nativeHTTPSSEFastMethodNotFoundPreserves404BeforeDeferredCommit
)

[[ "$EXPECTED_HTTP_SHA" =~ ^[0-9a-f]{40}$ ]]
mkdir -p "$PARENT"
PARENT="$(cd "$PARENT" && pwd)"
case "$PARENT/" in "$ROOT/"*) echo "Evidence must be outside checkout" >&2; exit 64;; esac
EVIDENCE="$(mktemp -d "$PARENT/conservative-macos27-XXXXXX")"
export SDKROOT="${SDKROOT:-$(xcrun --sdk macosx --show-sdk-path)}"

run() {
    local label="$1"; shift
    local log="$EVIDENCE/$label.log"
    echo "=== $label ==="
    set +e
    "$@" >"$log" 2>&1
    local status=$?
    set -e
    cat "$log"
    printf '%s\t%s\n' "$label" "$status" >> "$EVIDENCE/stages.tsv"
    if [[ "$status" -ne 0 ]]; then
        echo "FAILED: $label (exit $status)" >&2
        return "$status"
    fi
}

verify_nio_revert() {
    local nio="$ROOT/.build/checkouts/swift-nio"
    [[ "$(git -C "$nio" rev-parse HEAD)" == "$NIO_TAG_SHA" ]]
    local changed
    changed="$(git -C "$nio" diff HEAD --name-only | LC_ALL=C sort)"
    local expected
    expected="$(printf '%s\n' \
      Sources/NIOPosix/BaseSocketChannel.swift \
      Sources/NIOPosix/SelectorGeneric.swift \
      Tests/NIOPosixTests/SocketChannelTest.swift \
      Tests/NIOPosixTests/SyscallAbstractionLayer.swift | LC_ALL=C sort)"
    [[ "$changed" == "$expected" ]]
    grep -Eq 'return false[[:space:]]+// rdar://53656794' "$nio/Sources/NIOPosix/SelectorGeneric.swift"
    ! grep -Fq 'if #available(macOS 27, *)' "$nio/Sources/NIOPosix/SelectorGeneric.swift"
    ! grep -Fq 'isEarlyEOFDeliveryWorkingForSocketAddress' "$nio/Sources/NIOPosix/BaseSocketChannel.swift"
    git -C "$nio" diff HEAD --check
}

{
    printf 'source=%s\n' "$(git -C "$ROOT" rev-parse HEAD)"
    printf 'expected_source=%s\n' "$EXPECTED_HTTP_SHA"
    printf 'host=%s\n' "$(hostname)"
    printf 'os=%s\n' "$(sw_vers -productVersion)"
    printf 'build=%s\n' "$(sw_vers -buildVersion)"
    printf 'architecture=%s\n' "$(uname -m)"
    printf 'xcode=%s\n' "$(xcodebuild -version | tr '\n' ' ')"
    printf 'swift=%s\n' "$(swift --version | tr '\n' ' ')"
} | tee "$EVIDENCE/provenance.txt"

[[ "$(git -C "$ROOT" rev-parse HEAD)" == "$EXPECTED_HTTP_SHA" ]]
[[ -z "$(git -C "$ROOT" status --porcelain --untracked-files=all)" ]]
[[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]]
[[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 27 ]]
swift --version | grep -Eq 'Swift version 6\.4\.2([[:space:]]|$)'
xcodebuild -version | grep -Eq '^Xcode 27\.2([[:space:]]|$)'

cp "$ROOT/Package.resolved" "$EVIDENCE/Package.resolved.before"
run resolve-root swift package resolve
cp "$ROOT/Package.resolved" "$EVIDENCE/Package.resolved.after"

python3 - "$EVIDENCE/Package.resolved.before" "$EVIDENCE/Package.resolved.after" <<'PY'
import json, sys
def pins(path):
    data=json.load(open(path, encoding="utf-8"))
    if data.get("version") != 3:
        raise SystemExit("unexpected Package.resolved format")
    result={p["identity"]: (p["kind"],p["location"],p["state"]) for p in data["pins"]}
    if len(result) != len(data["pins"]):
        raise SystemExit("duplicate Package.resolved identity")
    return result
before, after = map(pins, sys.argv[1:])
if before != after:
    raise SystemExit("SwiftPM changed dependency pins during resolution")
nio=after.get("swift-nio")
if nio is None or nio[2] != {"revision":"b003027fc38b649a43e9aad77c3d4e4a2c5b6997","version":"2.105.2"}:
    raise SystemExit("unexpected SwiftNIO pin")
PY

NIO="$ROOT/.build/checkouts/swift-nio"
[[ -d "$NIO/.git" || -f "$NIO/.git" ]]
[[ "$(git -C "$NIO" rev-parse HEAD)" == "$NIO_TAG_SHA" ]]
git -C "$NIO" merge-base --is-ancestor "$REVERT_COMMIT" HEAD
[[ -z "$(git -C "$NIO" status --porcelain)" ]]
run revert-swift-nio-pr3783 git -C "$NIO" revert --no-commit "$REVERT_COMMIT"
verify_nio_revert
git -C "$NIO" diff HEAD --binary > "$EVIDENCE/swift-nio-pr3783-revert.patch"
shasum -a 256 "$EVIDENCE/swift-nio-pr3783-revert.patch" > "$EVIDENCE/swift-nio-pr3783-revert.sha256"
git -C "$NIO" diff HEAD --stat > "$EVIDENCE/swift-nio-pr3783-revert.stat"
printf '%s\n' "$NIO_TAG_SHA" > "$EVIDENCE/swift-nio-head.txt"

run nio-debug-tcp-saturation swift test --package-path "$NIO" --filter testLotsOfWritesWhilstOtherSideNotReading -j 2
grep -Fq "Test Case '-[NIOPosixTests.StreamChannelTest testLotsOfWritesWhilstOtherSideNotReading]' passed" "$EVIDENCE/nio-debug-tcp-saturation.log"
run nio-release-tcp-saturation swift test --package-path "$NIO" -c release --filter testLotsOfWritesWhilstOtherSideNotReading -j 2
grep -Fq "Test Case '-[NIOPosixTests.StreamChannelTest testLotsOfWritesWhilstOtherSideNotReading]' passed" "$EVIDENCE/nio-release-tcp-saturation.log"
verify_nio_revert

for configuration in debug release; do
    for test_case in "${CASES[@]}"; do
        run "$configuration-$test_case" swift test --force-resolved-versions -c "$configuration" -j 2 --filter "$test_case"
        grep -Fq "$test_case() passed" "$EVIDENCE/$configuration-$test_case.log"
        verify_nio_revert
    done
    run "http-sdk-$configuration" swift test --force-resolved-versions -c "$configuration" -j 2
    grep -Eq "Test run with [1-9][0-9]* tests in" "$EVIDENCE/http-sdk-$configuration.log"
    if grep -qi "known issue" "$EVIDENCE/http-sdk-$configuration.log"; then
        echo "Known-issue result is not admissible" >&2
        exit 1
    fi
    verify_nio_revert
done

[[ -z "$(git -C "$ROOT" status --porcelain --untracked-files=all)" ]]
cat > "$EVIDENCE/receipt.json" <<JSON
{
  "schema": 1,
  "gate": "H1.4_CONSERVATIVE_MACOS27",
  "status": "PASS_NO_EARLY_EOF_TESTS",
  "http_commit": "$EXPECTED_HTTP_SHA",
  "swift_nio_tag": "$NIO_TAG_SHA",
  "swift_nio_version": "$NIO_VERSION",
  "reverted_upstream_commit": "$REVERT_COMMIT",
  "scope": "Native macOS 27 ARM64; exact SwiftNIO 2.105.2 with only PR #3783 reverted in disposable checkout; NIO TCP saturation regression and HTTP Debug/Release tests",
  "production_dependency_pin_changed": false,
  "upstream_repository_modified": false
}
JSON
python3 - "$EVIDENCE" <<'PY'
import hashlib, json, pathlib, sys
root=pathlib.Path(sys.argv[1])
items={}
for p in sorted(root.rglob("*")):
    if p.is_file() and p.name != "SHA256SUMS.json":
        data=p.read_bytes()
        items[p.relative_to(root).as_posix()]={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
(root/"SHA256SUMS.json").write_text(json.dumps(items,indent=2,sort_keys=True)+"\n")
PY
ARCHIVE="$PARENT/u00b-h1.4-conservative-macos27-$(date -u +%Y%m%dT%H%M%SZ).tar.gz"
tar -czf "$ARCHIVE" -C "$EVIDENCE" .
echo "EVIDENCE_DIR=$EVIDENCE"
echo "RETURN_ARCHIVE=$ARCHIVE"
shasum -a 256 "$ARCHIVE"
