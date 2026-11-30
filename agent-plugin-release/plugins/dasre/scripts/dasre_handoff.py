#!/usr/bin/env python3
"""Versioned data-only cross-plugin evidence handoff. No code execution or network."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import sys

HANDOFF = "hidden-canopy.plugin-handoff.v1"
RECEIPT = "hidden-canopy.plugin-receipt.v1"
OPERATION = "evidence.validate"
MAX_JSON_BYTES = 65536
MAX_ARTIFACT_BYTES = 65536
HASH = re.compile(r"sha256:[a-f0-9]{64}\Z")
CORRELATION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
SEMVER = re.compile(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\Z")
PROFILES = {
    "foundry": ("foundry-metadata-receipt", "static-model-metadata"),
    "cartographer": ("cartographer-asset-receipt", "static-asset-metadata"),
    "vanta-public-core": ("vanta-public-evidence-receipt", "public-source-evidence"),
    "elucidary": ("elucidary-repository-receipt", "static-repository-analysis"),
}

class Failure(Exception):
    def __init__(self,code):
        self.code=code
        super().__init__(code)

def clean_json(obj):
    return json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")

def sha(data):
    return "sha256:"+hashlib.sha256(data).hexdigest()

def digest_ok(value):
    return isinstance(value,str) and HASH.fullmatch(value) is not None

def integer(value,low,high):
    return type(value) is int and low<=value<=high

def exact(value,keys):
    return type(value) is dict and set(value)==set(keys)

def strict_json(data):
    if len(data)>MAX_JSON_BYTES:
        raise Failure("INPUT_LIMIT")
    def no_dupes(pairs):
        ret={}
        for key,value in pairs:
            if key in ret:
                raise Failure("DUPLICATE_KEY")
            ret[key]=value
        return ret
    def no_float(_):
        raise Failure("INVALID_JSON")
    try:
        return json.loads(data.decode("utf-8"),object_pairs_hook=no_dupes,
                          parse_float=no_float,parse_constant=no_float)
    except (UnicodeError,ValueError,RecursionError) as exc:
        raise Failure("INVALID_JSON") from exc

def read_file(filename):
    path=Path(filename)
    try:
        if path.is_symlink() or (hasattr(path,"is_junction") and path.is_junction()):
            raise Failure("INPUT_FILE_SCOPE")
        p=path.resolve(strict=True)
        if not stat.S_ISREG(p.stat().st_mode):
            raise Failure("INPUT_FILE_SCOPE")
        with p.open("rb") as f:
            data=f.read(MAX_JSON_BYTES+1)
    except OSError as exc:
        raise Failure("INPUT_FILE_SCOPE") from exc
    return strict_json(data)

def admit(value):
    fields={"schema","producer","consumer","operation","input"}
    if type(value) is not dict or set(value) not in (fields, fields|{"correlation_id"}):
        raise Failure("INVALID_ENVELOPE")
    if value["schema"]!=HANDOFF or value["consumer"]!="dasre" or value["operation"]!=OPERATION:
        raise Failure("UNSUPPORTED_CONTRACT")
    producer=value["producer"]
    if not isinstance(producer,str) or producer not in PROFILES:
        raise Failure("UNSUPPORTED_PRODUCER")
    if "correlation_id" in value and (not isinstance(value["correlation_id"],str) or
                                      not CORRELATION.fullmatch(value["correlation_id"])):
        raise Failure("INVALID_CORRELATION_ID")
    data=value["input"]
    if not exact(data,{"artifact_kind","artifact_sha256","artifact_bytes","producer_receipt_id","summary"}):
        raise Failure("INVALID_EVIDENCE")
    kind,scope=PROFILES[producer]
    if data["artifact_kind"]!=kind or not digest_ok(data["artifact_sha256"]) or not digest_ok(data["producer_receipt_id"]):
        raise Failure("INVALID_ARTIFACT_ID")
    if not integer(data["artifact_bytes"],1,MAX_ARTIFACT_BYTES):
        raise Failure("INVALID_ARTIFACT_SIZE")
    summary=data["summary"]
    if not exact(summary,{"status","scope","contract_tier"}) or summary["status"]!="metadata_admitted" or (
        summary["scope"]!=scope or summary["contract_tier"] not in ("observed","experimental")):
        raise Failure("INVALID_SUMMARY")
    return producer,data

def prove_attachment(producer,data,artifact):
    keys={"schema","producer","operation","status","code","input_sha256","evidence","receipt_id"}
    if not exact(artifact,keys):
        raise Failure("INVALID_PRODUCER_RECEIPT")
    if artifact["schema"]!=RECEIPT or artifact["producer"]!=producer or artifact["status"]!="accepted":
        raise Failure("INVALID_PRODUCER_RECEIPT")
    if not digest_ok(artifact["input_sha256"]) or not digest_ok(artifact["receipt_id"]):
        raise Failure("INVALID_PRODUCER_RECEIPT")
    validate_producer_evidence(producer,artifact["operation"],artifact["code"],artifact["evidence"],data["summary"])
    raw=clean_json(artifact)
    if len(raw)!=data["artifact_bytes"] or sha(raw)!=data["artifact_sha256"]:
        raise Failure("ARTIFACT_DIGEST_MISMATCH")
    body={k:v for k,v in artifact.items() if k!="receipt_id"}
    if sha(clean_json(body))!=artifact["receipt_id"] or artifact["receipt_id"]!=data["producer_receipt_id"]:
        raise Failure("PRODUCER_RECEIPT_ID_MISMATCH")

def validate_producer_evidence(producer,operation,code,evidence,summary):
    if producer=="foundry":
        if operation!="model.preflight" or code!="METADATA_ADMITTED":
            raise Failure("INVALID_PRODUCER_OPERATION")
        if not exact(evidence,{"scope","model","profile","format","limitation"}) or evidence["scope"]!="static-model-metadata":
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        if evidence["limitation"]!="Static metadata only. No tensor, file, hardware, execution, inference, training, authority, or promotion attestation.":
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        tiers={"hf_gpt2_native_v1":"observed","ida_lattice_native_v1":"observed","generic_moe_native_v1":"experimental"}
        model=evidence["model"]
        if not exact(model,{"model_contract_id","tier"}) or not isinstance(model["model_contract_id"],str) or model["model_contract_id"] not in tiers:
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        if model["tier"]!=tiers[model["model_contract_id"]] or model["tier"]!=summary["contract_tier"]:
            raise Failure("INCONSISTENT_PRODUCER_EVIDENCE")
        profile=evidence["profile"]
        if profile is not None and profile!={"profile_id":"cuda-local","backend":"cuda","channel":"stable","basis":"bundled public declaration"}:
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        fmt=evidence["format"]
        if fmt is not None and (not exact(fmt,{"mode","basis"}) or fmt["mode"] not in ("base_model","resume") or fmt["basis"]!="user-supplied metadata projection; no files inspected"):
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        return
    if producer=="elucidary":
        if operation!="repository.scan.summary" or code!="STATIC_EVIDENCE_RECORDED":
            raise Failure("INVALID_PRODUCER_OPERATION")
        bounds={"files_inspected":200,"node_count":600,"edge_count":3000,"static_edges":3000,
                "inferred_edges":3000,"warning_count":400,"unsupported_files":1000000}
        flags={"coverage_lower_bound","graph_edge_cap_reached","graph_item_cap_reached"}
        if not exact(evidence,{"scanner_version",*bounds,*flags}):
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        if not isinstance(evidence["scanner_version"],str) or not SEMVER.fullmatch(evidence["scanner_version"]):
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        if any(not integer(evidence[k],0,cap) for k,cap in bounds.items()) or any(type(evidence[k]) is not bool for k in flags):
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        if evidence["static_edges"]+evidence["inferred_edges"]!=evidence["edge_count"]:
            raise Failure("INCONSISTENT_PRODUCER_EVIDENCE")
        return
    if producer=="cartographer":
        if operation!="asset.metadata.describe" or code!="ASSET_RECEIPT_ACCEPTED":
            raise Failure("INVALID_PRODUCER_OPERATION")
        if not exact(evidence,{"artifact_kind","scope","contract_tier","workflow","input_count","output_count","step_count"}):
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        if (evidence["artifact_kind"],evidence["scope"])!=PROFILES[producer] or evidence["contract_tier"]!=summary["contract_tier"]:
            raise Failure("INCONSISTENT_PRODUCER_EVIDENCE")
        if evidence["workflow"] not in ("preflight","demo","validate","convert","prepare","inspect") or not (
            integer(evidence["input_count"],0,256) and integer(evidence["output_count"],0,256) and integer(evidence["step_count"],1,16)):
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        return
    if producer=="vanta-public-core":
        if operation!="public.evidence.describe" or code!="PUBLIC_EVIDENCE_ACCEPTED":
            raise Failure("INVALID_PRODUCER_OPERATION")
        if not exact(evidence,{"artifact_kind","scope","contract_tier","workflow","evidence_kind"}):
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        if (evidence["artifact_kind"],evidence["scope"])!=PROFILES[producer] or evidence["contract_tier"]!=summary["contract_tier"]:
            raise Failure("INCONSISTENT_PRODUCER_EVIDENCE")
        workflows=("verify_source_snapshot","verify_license_delivery","inventory_public_packages","inspect_headless_example_contract",
                   "inspect_public_sdk_contract","inspect_headless_example_output")
        kinds=("verification","manifest_metadata","source_contract_inspection","documented_interface_inspection","caller_supplied_output")
        if evidence["workflow"] not in workflows or evidence["evidence_kind"] not in kinds:
            raise Failure("UNSAFE_PRODUCER_EVIDENCE")
        return
    raise Failure("UNSUPPORTED_ATTACHMENT_PROFILE")

def response(status,code,input_sha256,evidence):
    result={"schema":RECEIPT,"producer":"dasre","operation":OPERATION,"status":status,
            "code":code,"input_sha256":input_sha256,"evidence":evidence}
    return {**result,"receipt_id":sha(clean_json(result))}

def handle(handoff,artifact=None):
    try:
        producer,data=admit(handoff)
        if artifact is not None:
            prove_attachment(producer,data,artifact)
        evidence={"source_producer":producer,**data,
                  "attachment_check":"canonical_receipt_match" if artifact is not None else "not_supplied",
                  "verification_scope":"canonical_receipt_consistency_only" if artifact is not None else "metadata_shape_only"}
        return response("accepted","METADATA_ADMITTED",sha(clean_json(handoff)),evidence)
    except Failure as exc:
        return response("rejected",exc.code,None,None)

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--capabilities",action="store_true",help="Emit the common capability manifest.")
    ap.add_argument("--handoff",help="Explicitly user-selected local JSON file. Default: bounded stdin.")
    ap.add_argument("--artifact-receipt",help="Optional separate explicitly selected producer receipt JSON.")
    args=ap.parse_args(argv)
    if args.capabilities:
        if args.handoff or args.artifact_receipt:
            ap.error("--capabilities cannot accept evidence arguments")
        manifest=Path(__file__).resolve().parents[1]/"interop"/"capabilities.json"
        print(clean_json(read_file(manifest)).decode("ascii"))
        return 0
    try:
        handoff=read_file(args.handoff) if args.handoff else strict_json(sys.stdin.buffer.read(MAX_JSON_BYTES+1))
        artifact=read_file(args.artifact_receipt) if args.artifact_receipt else None
        if args.artifact_receipt and artifact is None:
            raise Failure("INVALID_PRODUCER_RECEIPT")
        result=handle(handoff,artifact)
    except Failure as exc:
        result=response("rejected",exc.code,None,None)
    print(clean_json(result).decode("ascii"))
    return 0 if result["status"]=="accepted" else 2

if __name__=="__main__":
    raise SystemExit(main())



