#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""D1.2e.1 focused native witness only; never a full external gate."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("baseline_runner", root / "Scripts/qualify-core-a22d-d12-http.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
need, put, digest, capture = base.need, base.put, base.digest, base.capture


def qualify(runner, checkout, out):
    rows = []

    def run(label, args, cwd=checkout, timeout=2400, required=True):
        print(label + " ...", flush=True)
        with (out / (label + ".log")).open("wb") as log:
            with subprocess.Popen(args, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True) as proc:
                try:
                    rc = proc.wait(timeout=timeout)
                except BaseException:
                    try:
                        os.killpg(proc.pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
                    try:
                        proc.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid, signal.SIGKILL)
                        proc.wait(timeout=10)
                    rows.append({"step": label, "exit": proc.returncode, "interrupted": True, "argv": list(map(str, args))})
                    put(out / "steps.json", rows)
                    raise
        rows.append({"step": label, "exit": rc, "argv": list(map(str, args))})
        put(out / "steps.json", rows)
        print(label + ": exit " + str(rc), flush=True)
        if required:
            need(rc == 0, "failed step: " + label)
        return rc

    os.environ.update(LC_ALL="C", MCP_STRICT_RESOLUTION="1", SWIFT_BUILD_JOBS="2")
    arch = capture(["uname", "-sm"], root)
    swift = capture(["swift", "--version"], root)
    version = capture(["sw_vers", "-productVersion"], root)
    sdk = capture(["xcrun", "--sdk", "macosx", "--show-sdk-path"], root)
    put(out / "provenance.json", {"runner": runner, "runner_tree": capture(["git", "rev-parse", "HEAD^{tree}"], root),
                                 "http": base.HTTP, "core": base.CORE, "core_tree": base.CORE_TREE,
                                 "arch": arch, "swift": swift, "os": version, "sdk": sdk,
                                 "xcode": capture(["xcodebuild", "-version"], root)})
    need(arch == "Darwin arm64" and int(version.split(".")[0]) >= 27 and
         re.search(r"Swift version 6\.4\.2(?:\s|$)", swift), "toolchain differs")
    os.environ["SDKROOT"] = sdk
    sources = ("Scripts/probe-core-a22d-d12-http.py", "Scripts/probe-core-a22d-d12-http-attempts.py",
               "Scripts/qualify-core-a22d-d12-http.py", "Scripts/qualify-core-a22d-d12-http-focused.py",
               "Scripts/check-core-a16n-notifications.py", "Tools/Diagnostics/A22DHTTPIdentityProbe.swift")
    source_blobs = {}
    for path in sources:
        target = out / "source" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / path, target)
        blob = capture(["git", "hash-object", path], root)
        need(blob == capture(["git", "rev-parse", "HEAD:" + path], root), "source drift: " + path)
        source_blobs[path] = blob
    put(out / "source-blobs.json", source_blobs)
    probe = root / "Scripts/probe-core-a22d-d12-http-attempts.py"
    run("baseline-selftest", [sys.executable, "-I", str(root / sources[0]), "--selftest"], root, 120)
    run("attempt-selftest", [sys.executable, "-I", str(probe), "--selftest"], root, 120)
    run("clone", ["git", "clone", "--no-hardlinks", "--no-checkout", str(root), str(checkout)], root, 180)
    run("checkout", ["git", "checkout", "--detach", base.HTTP], timeout=60)
    need(capture(["git", "rev-parse", "HEAD"], checkout) == base.HTTP and
         not capture(["git", "status", "--porcelain"], checkout), "wrong/dirty B3 source")
    checker = root / "Scripts/check-core-a16n-notifications.py"
    run("seed", [sys.executable, "-I", str(checker), "seed", base.CORE, str(out)], timeout=60)
    run("resolve-root", ["swift", "package", "resolve"])
    run("resolve-fixture", ["swift", "package", "--package-path", base.FIXTURE, "resolve"])
    before = {p: digest(checkout / p) for p in base.INPUTS}
    put(out / "inputs-before.json", before)

    def archive_inputs(label):
        for p in base.INPUTS:
            target = out / "input-bytes" / label / p
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(checkout / p, target)
            need(digest(target) == before[p], "archived input drift: " + p)

    def integrity(label):
        run("verify-" + label, [sys.executable, "-I", str(checker), "verify", str(out)], timeout=120)
        now = {p: digest(checkout / p) for p in base.INPUTS}
        put(out / ("inputs-" + label + ".json"), now)
        need(now == before, "dependency byte drift: " + label)
        base.verify_disposable_status(checkout, out / ("status-" + label + ".txt"))
        checkouts = {}
        for name, workspace in (("root", checkout), ("fixture", checkout / base.FIXTURE)):
            cores = [p for p in (workspace / ".build/checkouts").iterdir() if p.name.lower() == "swift-mcp-server"]
            need(len(cores) == 1, "missing Core checkout: " + name)
            sha = capture(["git", "rev-parse", "HEAD"], cores[0])
            tree = capture(["git", "rev-parse", "HEAD^{tree}"], cores[0])
            clean = not capture(["git", "status", "--porcelain=v1", "--untracked-files=all"], cores[0])
            checkouts[name] = {"sha": sha, "tree": tree, "clean": clean}
            need(sha == base.CORE and tree == base.CORE_TREE and clean, "wrong/dirty Core: " + name)
        put(out / ("core-" + label + ".json"), checkouts)

    archive_inputs("before")
    integrity("resolved")
    results = []
    for mode in ("debug", "release"):
        rc = run(mode + "-identity", [sys.executable, "-I", str(probe), str(checkout), mode, str(out / mode)], required=False)
        # A failing focused witness must not suppress the other mode if the
        # immutable dependency/source checks still pass. No test retries.
        integrity(mode)
        row = {"mode": mode, "exit": rc}
        if rc == 0:
            identity = json.loads((out / mode / "decision.json").read_text())
            attempt = json.loads((out / mode / "attempt-decision.json").read_text())
            need(identity == {"outcome": "PASS_A22D_HTTP_IDENTITY", "mode": mode, "peer_joined": True,
                              "requests": 13, "calls": 6, "rejection_receipts": 4}
                 and attempt == {"outcome": "PASS_A22D_HTTP_ATTEMPTS", "attempts": 13}, "missing focused receipt")
            row.update(identity=identity, attempts=attempt)
        results.append(row)
        put(out / "focused-legs.json", results)
    archive_inputs("after")
    need(not capture(["git", "status", "--porcelain=v1", "--untracked-files=all"], root), "runner source drift")
    need(len(rows) == 12, "unexpected stage inventory")
    ok = all(x["exit"] == 0 for x in results)
    put(out / "decision.json", {"outcome": "PASS_SCOPED_A22D_D12_HTTP_FOCUSED" if ok else "FOCUSED_DIAGNOSTIC_REVIEW_REQUIRED",
                                "legs": results, "integrity": "PASS", "full_external_gate": "NOT_EVALUATED",
                                "release_gate": "NOT_EVALUATED"})
    return 0 if ok else 1


def main():
    need(len(sys.argv) == 3, "usage: focused RUNNER_SHA EVIDENCE_DIR")
    runner, dest = sys.argv[1], Path(sys.argv[2]).expanduser().resolve()
    need(re.fullmatch("[0-9a-f]{40}", runner) and capture(["git", "rev-parse", "HEAD"], root) == runner
         and not capture(["git", "status", "--porcelain=v1", "--untracked-files=all"], root), "wrong/dirty runner")
    need(dest != root and root not in dest.parents, "evidence must be outside runner checkout")
    dest.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="core-a22d-d12-http-focused-", dir=dest))
    work = Path(tempfile.mkdtemp(prefix="a22d-d12-focused-work-", dir=dest))
    rc = 1
    try:
        rc = qualify(runner, work / "http", out)
    except Exception as exc:
        (out / "error.txt").write_text(str(exc) + "\n")
        print("FAIL:", exc, file=sys.stderr)
    finally:
        put(out / "summary.json", {"exit_code": rc, "work": str(work)})
        with tarfile.open(str(out) + ".tar.gz", "w:gz") as tar:
            tar.add(out, arcname=".")
        print(f"ARCHIVE: {out}.tar.gz (exit {rc})", flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
