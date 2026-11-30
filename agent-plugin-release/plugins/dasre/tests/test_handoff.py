"""Cross-plugin synthetic contract fixtures. No model/renderer/scanner execution."""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/"scripts/dasre_handoff.py"

def canonical(o):
    return json.dumps(o,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
def digest(o):
    return "sha256:"+hashlib.sha256(canonical(o)).hexdigest()
FAKE="sha256:"+"0"*64

PROFILES={
 "foundry":("foundry-metadata-receipt","static-model-metadata","model.preflight","METADATA_ADMITTED",{
     "scope":"static-model-metadata","model":{"model_contract_id":"hf_gpt2_native_v1","tier":"observed"},
     "profile":{"profile_id":"cuda-local","backend":"cuda","channel":"stable","basis":"bundled public declaration"},
     "format":None,
     "limitation":"Static metadata only. No tensor, file, hardware, execution, inference, training, authority, or promotion attestation."
 }),
 "cartographer":("cartographer-asset-receipt","static-asset-metadata","asset.metadata.describe","ASSET_RECEIPT_ACCEPTED",{
     "artifact_kind":"cartographer-asset-receipt","scope":"static-asset-metadata","contract_tier":"observed",
     "workflow":"validate","input_count":1,"output_count":0,"step_count":1
 }),
 "vanta-public-core":("vanta-public-evidence-receipt","public-source-evidence","public.evidence.describe","PUBLIC_EVIDENCE_ACCEPTED",{
     "artifact_kind":"vanta-public-evidence-receipt","scope":"public-source-evidence","contract_tier":"observed",
     "workflow":"verify_source_snapshot","evidence_kind":"verification"
 }),
 "elucidary":("elucidary-repository-receipt","static-repository-analysis","repository.scan.summary","STATIC_EVIDENCE_RECORDED",{
     "scanner_version":"0.3.0","files_inspected":3,"node_count":4,"edge_count":3,"static_edges":2,"inferred_edges":1,
     "warning_count":0,"unsupported_files":0,"coverage_lower_bound":False,
     "graph_edge_cap_reached":False,"graph_item_cap_reached":False
 })
}

def fixture(producer):
    kind,scope,operation,code,evidence=PROFILES[producer]
    a={"schema":"hidden-canopy.plugin-receipt.v1","producer":producer,"operation":operation,
       "status":"accepted","code":code,"input_sha256":FAKE,"evidence":copy.deepcopy(evidence)}
    a["receipt_id"]=digest(a)
    h={"schema":"hidden-canopy.plugin-handoff.v1","producer":producer,"consumer":"dasre","operation":"evidence.validate",
       "input":{"artifact_kind":kind,"artifact_sha256":digest(a),"artifact_bytes":len(canonical(a)),
                "producer_receipt_id":a["receipt_id"],"summary":{"status":"metadata_admitted",
                "scope":scope,"contract_tier":"observed"}},"correlation_id":"fixture-1"}
    return h,a

def call(value,expected,*,args=(),raw=False):
    b=value if raw else canonical(value)
    p=subprocess.run([sys.executable,str(CLI),*args],input=b,capture_output=True,timeout=20)
    assert p.returncode==expected,(p.returncode,expected,p.stdout[:1000],p.stderr[:1000])
    o=json.loads(p.stdout)
    assert o["schema"]=="hidden-canopy.plugin-receipt.v1"
    assert o["receipt_id"]==digest({k:v for k,v in o.items() if k!="receipt_id"})
    assert o["status"]==("accepted" if expected==0 else "rejected")
    if expected!=0: assert o["input_sha256"] is None and o["evidence"] is None
    else: assert o["input_sha256"]==digest(value)
    return o

def main():
    passed=[]
    with tempfile.TemporaryDirectory(prefix="dasre-interop-",dir=ROOT.parent) as td:
        file=Path(td)/"receipt.json"
        for producer in PROFILES:
            h,a=fixture(producer)
            one=call(h,0)
            assert one["evidence"]["attachment_check"]=="not_supplied"
            assert one["evidence"]["verification_scope"]=="metadata_shape_only"
            assert one==call(h,0)
            file.write_text(json.dumps(a,indent=2),encoding="utf-8")
            two=call(h,0,args=("--artifact-receipt",str(file)))
            assert two["evidence"]["attachment_check"]=="canonical_receipt_match"
            assert two["evidence"]["verification_scope"]=="canonical_receipt_consistency_only"
            assert two!=one
            passed.append(producer+":metadata+canonical-attached-receipt")
        h,a=fixture("elucidary")
        # Even matching metadata cannot admit unknown fields or content.
        for field,mutate,expected in [
          ("bad-schema",lambda x:x.update(schema="hidden-canopy.plugin-handoff.v99"),"UNSUPPORTED_CONTRACT"),
          ("wrong-consumer",lambda x:x.update(consumer="foundry"),"UNSUPPORTED_CONTRACT"),
          ("wrong-operation",lambda x:x.update(operation="run"),"UNSUPPORTED_CONTRACT"),
          ("unknown-producer",lambda x:x.update(producer="unknown"),"UNSUPPORTED_PRODUCER"),
          ("unsafe-envelope-field",lambda x:x.update(command="test"),"INVALID_ENVELOPE"),
          ("unsafe-evidence-field",lambda x:x["input"].update(path="test"),"INVALID_EVIDENCE"),
          ("wrong-kind",lambda x:x["input"].update(artifact_kind="foundry-metadata-receipt"),"INVALID_ARTIFACT_ID"),
          ("bool-size",lambda x:x["input"].update(artifact_bytes=True),"INVALID_ARTIFACT_SIZE"),
          ("unsafe-correlation",lambda x:x.update(correlation_id="../test"),"INVALID_CORRELATION_ID"),
          ("unknown-summary",lambda x:x["input"]["summary"].update(status="VERIFIED"),"INVALID_SUMMARY")
        ]:
            bad=copy.deepcopy(h); mutate(bad)
            assert call(bad,2)["code"]==expected
            passed.append(field)
        assert call(b'{"schema":"one","schema":"two"}',2,raw=True)["code"]=="DUPLICATE_KEY"
        assert call(b'{"x":1.2}',2,raw=True)["code"]=="INVALID_JSON"
        assert call(b'{"x":NaN}',2,raw=True)["code"]=="INVALID_JSON"
        assert call(b'x'*65537,2,raw=True)["code"]=="INPUT_LIMIT"
        passed+=["duplicate-keys","floats","non-finite","bounded-input"]
        # Attach receipt with changed valid bounded metadata but stale handoff.
        a["evidence"]["files_inspected"]+=1
        file.write_bytes(canonical(a))
        assert call(h,2,args=("--artifact-receipt",str(file)))["code"]=="ARTIFACT_DIGEST_MISMATCH"
        passed.append("attachment-digest-mismatch")
        # Full digest matches forged canonical metadata but own ID is stale.
        h["input"]["artifact_sha256"]=digest(a)
        h["input"]["artifact_bytes"]=len(canonical(a))
        assert call(h,2,args=("--artifact-receipt",str(file)))["code"]=="PRODUCER_RECEIPT_ID_MISMATCH"
        passed.append("producer-receipt-id-mismatch")
        # Even a self-consistent canonical receipt cannot introduce arbitrary fields.
        a["evidence"]["untrusted_text"]="arbitrary test text"
        a["receipt_id"]=digest({k:v for k,v in a.items() if k!="receipt_id"})
        h["input"].update(artifact_sha256=digest(a),artifact_bytes=len(canonical(a)),producer_receipt_id=a["receipt_id"])
        file.write_bytes(canonical(a))
        assert call(h,2,args=("--artifact-receipt",str(file)))["code"]=="UNSAFE_PRODUCER_EVIDENCE"
        passed.append("unknown-attachment-field")
        # JSON null is not a supplied producer receipt.
        file.write_bytes(b"null")
        assert call(h,2,args=("--artifact-receipt",str(file)))["code"]=="INVALID_PRODUCER_RECEIPT"
        passed.append("null-attachment")
    print(json.dumps({"synthetic_only":True,"passed":len(passed),"groups":passed,
      "not_proven":["source authenticity","original asset bytes","runtime execution","host plugin invocation"]},indent=2))

if __name__=="__main__":
    main()
