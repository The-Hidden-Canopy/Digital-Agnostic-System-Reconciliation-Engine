#!/usr/bin/env python3
"""DASRE local helper. No remote service, arbitrary commands, or approval authority."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import zipfile

VERSION = "0.2.0"
SCHEMA = "dasre.plugin.receipt/v1"
MAX_ARCHIVE = 32 * 1024 * 1024
MAX_EXPANDED = 128 * 1024 * 1024
MAX_ENTRIES = 5000
MAX_STREAM = 2 * 1024 * 1024
TIMEOUT_SECONDS = 45


def stable_json(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return "sha256:" + hashlib.sha256(value).hexdigest()


def receipt(operation, status, error=None, data=None, evidence=None):
    body = {
        "schema": SCHEMA, "plugin_version": VERSION, "operation": operation,
        "status": status, "error": error, "data": data or {}, "evidence": evidence or {},
        "authority": {"claim_approval": "HUMAN_ONLY", "input_scope": "EXPLICIT_LOCAL_ARTIFACT",
                      "network": "NONE_BY_HELPER", "writes": "TEMPORARY_SNAPSHOT_ONLY"},
    }
    return {**body, "receipt_id": digest(stable_json(body).encode("utf-8"))}


class Failure(Exception):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def source_root(value):
    if value is None:
        return None
    try:
        root = Path(value).resolve(strict=True)
    except OSError as exc:
        raise Failure("INVALID_TRUSTED_SOURCE", "The explicitly chosen trusted source checkout is absent.") from exc
    if not root.is_dir() or not (root / "src" / "verifier_lab" / "cli.py").is_file():
        raise Failure("INVALID_TRUSTED_SOURCE", "Expected an explicitly chosen trusted DASRE source checkout.")
    return root


def command(source, *args):
    # Normal installs are isolated from the CWD/PYTHONPATH. A developer may
    # explicitly select a trusted source checkout at invocation time.
    if source is None:
        return [sys.executable, "-I", "-m", "verifier_lab.cli", *args]
    bootstrap = ("import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); "
                 "runpy.run_module('verifier_lab.cli',run_name='__main__')")
    return [sys.executable, "-I", "-c", bootstrap, str(source / "src"), *args]


def invoke(source, *args):
    """Fixed CLI command only; bounded output/time; no shell interpolation."""
    try:
        with tempfile.TemporaryDirectory(prefix="dasre-helper-") as isolated:
            proc = subprocess.Popen(command(source, *args), cwd=isolated,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            streams = {"stdout": bytearray(), "stderr": bytearray()}
            overflow = threading.Event()
            def pump(name, stream):
                while True:
                    chunk = stream.read(8192)
                    if not chunk:
                        break
                    target = streams[name]
                    if len(target) + len(chunk) > MAX_STREAM:
                        overflow.set()
                        try:
                            proc.kill()
                        except ProcessLookupError:
                            pass
                        break
                    target.extend(chunk)
            workers = [threading.Thread(target=pump, args=(name, stream), daemon=True)
                       for name, stream in (("stdout", proc.stdout), ("stderr", proc.stderr))]
            for worker in workers:
                worker.start()
            try:
                code = proc.wait(timeout=TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise Failure("CLI_TIMEOUT", "The DASRE process did not finish within the helper's time limit.")
            finally:
                for worker in workers:
                    worker.join(2)
                proc.stdout.close()
                proc.stderr.close()
            if overflow.is_set():
                raise Failure("CLI_OUTPUT_LIMIT", "The DASRE process exceeded the helper's output bound.")
            return code, bytes(streams["stdout"]), bytes(streams["stderr"])
    except OSError as exc:
        raise Failure("CLI_START_FAILED", "Could not start the explicitly selected local DASRE runtime.") from exc


def preflight(source):
    code, out, err = invoke(source, "--help")
    if code != 0:
        return receipt("preflight", "BLOCKED", {"code": "CLI_UNAVAILABLE", "message":
                       "Install the trusted public DASRE application first; no automatic install or fallback."},
                       evidence={"exit_code": code, "stderr_sha256": digest(err)})
    required = ("import", "candidates", "approve", "check", "export", "verify-package")
    try:
        doc = out.decode("utf-8")
    except UnicodeDecodeError:
        raise Failure("CLI_PROTOCOL_ERROR", "CLI help was not decodable.")
    missing = [name for name in required if name not in doc]
    if missing:
        return receipt("preflight", "BLOCKED", {"code":"CLI_CONTRACT_MISMATCH", "message":"Required commands not observed."},
                       data={"missing":missing}, evidence={"exit_code":code,"help_sha256":digest(out)})
    linux = platform.system() == "Linux"
    bwrap = shutil.which("bwrap") is not None
    parser = ("REQUIRED_BOUNDARY_RUNTIME_VALIDATION_NEEDED" if linux and bwrap else
              "REQUIRED_BOUNDARY_NOT_CONFIRMED")
    return receipt("preflight", "READY", data={"python": platform.python_version(),
        "host": platform.system(), "observed_commands": list(required), "runtime_mode":
        "TRUSTED_SOURCE" if source else "INSTALLED", "parser_isolation": parser,
        "portable_parser_automatically_selected": False,
        "scope": "CLI shape observed; real-document parser boundary is not certified."},
        evidence={"exit_code":code,"help_sha256":digest(out)})


def special_link(path):
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def selected_zip(root_arg, relative):
    # This is an intentionally narrow ZIP-only API. For directories, use the
    # documented local CLI outside the helper after explicit review.
    root = Path(root_arg)
    if special_link(root):
        raise Failure("PATH_SCOPE", "Artifact root cannot be a link or junction.")
    try:
        root = root.resolve(strict=True)
    except OSError as exc:
        raise Failure("PATH_SCOPE", "Artifact root does not exist.") from exc
    p = Path(relative)
    if not root.is_dir() or p.is_absolute() or p.anchor or not p.parts or any(x in ("..",".") or ":" in x for x in p.parts):
        raise Failure("PATH_SCOPE", "Use a relative ZIP path beneath the explicitly approved artifact root.")
    candidate = root
    for part in p.parts:
        candidate /= part
        if special_link(candidate):
            raise Failure("PATH_SCOPE", "Links and junctions are not accepted in artifact paths.")
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(root)
        st = resolved.stat()
    except (OSError, ValueError) as exc:
        raise Failure("PATH_SCOPE", "Artifact is absent or outside the explicitly approved root.") from exc
    if resolved.suffix.lower() != ".zip" or not stat.S_ISREG(st.st_mode):
        raise Failure("UNSUPPORTED_ARTIFACT", "The helper accepts only ordinary exported ZIP files.")
    if st.st_size > MAX_ARCHIVE:
        raise Failure("ARTIFACT_LIMIT", "Archive exceeds the helper's 32 MiB compressed limit.")
    return resolved


def snapshot(path, target):
    with path.open("rb") as src, target.open("xb") as dst:
        hasher = hashlib.sha256()
        size = 0
        for chunk in iter(lambda: src.read(65536), b""):
            size += len(chunk)
            if size > MAX_ARCHIVE:
                raise Failure("ARTIFACT_LIMIT", "Archive exceeds the helper's 32 MiB compressed limit.")
            hasher.update(chunk)
            dst.write(chunk)
    return "sha256:" + hasher.hexdigest(), size


def archive_bounds(path):
    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            if len(entries)>MAX_ENTRIES or sum(i.file_size for i in entries)>MAX_EXPANDED:
                raise Failure("ARTIFACT_LIMIT", "Archive exceeds helper entry/expanded byte bounds.")
            if any(i.flag_bits & 1 for i in entries):
                raise Failure("UNSUPPORTED_ARTIFACT", "Encrypted archive entries are not accepted.")
    except zipfile.BadZipFile as exc:
        raise Failure("INVALID_ARTIFACT", "Artifact is not a valid ZIP archive.") from exc


def verify(source, root, relative):
    path = selected_zip(root, relative)
    with tempfile.TemporaryDirectory(prefix="dasre-snapshot-") as folder:
        copy = Path(folder) / "package.zip"
        sha, size = snapshot(path, copy)
        artifact = {"artifact_sha256": sha, "artifact_bytes": size}
        try:
            archive_bounds(copy)
            code, out, err = invoke(source, "verify-package", str(copy))
        except Failure as exc:
            return receipt("verify-package", "BLOCKED", {"code":exc.code,"message":str(exc)}, evidence=artifact)
        evidence = {**artifact,"cli_exit_code":code, "cli_stdout_sha256":digest(out), "cli_stderr_sha256":digest(err)}
        if code not in (0,3):
            return receipt("verify-package", "ERROR", {"code":"CLI_OPERATIONAL_FAILURE",
                           "message":"DASRE did not complete verification."}, evidence=evidence)
        try:
            raw = json.loads(out)
            expected = "VERIFIED" if code == 0 else "REJECTED"
            if not isinstance(raw,dict) or raw.get("status")!=expected or not isinstance(raw.get("checks"),list):
                raise ValueError("checker status/exit mismatch")
            checks=raw["checks"]
            if any(not isinstance(c,dict) or type(c.get("ok")) is not bool for c in checks):
                raise ValueError("malformed checks")
            failed=sum(not c["ok"] for c in checks)
            if expected=="VERIFIED" and (not checks or failed):
                raise ValueError("inconsistent successful checker response")
        except (UnicodeError,ValueError,TypeError):
            return receipt("verify-package", "ERROR", {"code":"CLI_PROTOCOL_ERROR",
                           "message":"The checker output was malformed or inconsistent with its exit code."}, evidence=evidence)
        result={"checker_status": expected,"checks_total":len(checks),"checks_failed":failed,
                "interpretation":"Internal evidence package consistency and verdict re-derivation only; "
                "does not establish source truth, completeness, authorship, or legal compliance.",
                "raw_check_detail_retained":False}
        return receipt("verify-package",expected, None if code==0 else {
            "code":"PACKAGE_REJECTED","message":"The DASRE independent checker rejected this package."},
            data=result,evidence=evidence)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trusted-source-root", help="Optional explicit trusted development checkout (not inferred from inputs).")
    subs=parser.add_subparsers(dest="op",required=True)
    subs.add_parser("preflight")
    ver=subs.add_parser("verify-package")
    ver.add_argument("--artifact-root",required=True)
    ver.add_argument("--relative-zip",required=True)
    args=parser.parse_args(argv)
    try:
        source=source_root(args.trusted_source_root)
        result=preflight(source) if args.op=="preflight" else verify(source,args.artifact_root,args.relative_zip)
    except Failure as exc:
        result=receipt(args.op,"BLOCKED",{"code":exc.code,"message":str(exc)})
    except OSError:
        result=receipt(args.op,"ERROR",{"code":"LOCAL_IO_FAILURE","message":"Local file or process I/O failed."})
    print(stable_json(result))
    return {"READY":0,"VERIFIED":0,"REJECTED":3,"BLOCKED":2,"ERROR":4}[result["status"]]


if __name__=="__main__":
    raise SystemExit(main())
