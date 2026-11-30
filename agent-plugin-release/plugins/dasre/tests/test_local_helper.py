"""Offline integration regression using fictional tutorial fixtures only."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parents[1]
HELPER=HERE/"scripts"/"dasre_local.py"

def call(cmd,expected=0):
    p=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",timeout=90)
    if p.returncode!=expected:
        raise AssertionError((p.returncode,expected,cmd,p.stdout[-2000:],p.stderr[:500]))
    return json.loads(p.stdout)

def check_receipt(obj,expected):
    assert obj["schema"]=="dasre.plugin.receipt/v1"
    assert obj["status"]==expected
    assert obj["authority"]["claim_approval"]=="HUMAN_ONLY"
    rec_id=obj["receipt_id"]
    body={k:v for k,v in obj.items() if k!="receipt_id"}
    s=json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
    assert rec_id=="sha256:"+hashlib.sha256(s.encode()).hexdigest()
    return obj

def main(root):
    cmd=[sys.executable,str(HELPER),"--trusted-source-root",str(root)]
    def helper(*args,expected=0,status="VERIFIED"):
        return check_receipt(call(cmd+list(args),expected),status)
    pre=helper("preflight",status="READY")
    assert pre["data"]["portable_parser_automatically_selected"] is False
    with tempfile.TemporaryDirectory(prefix="dasre-fixture-",dir=HERE.parent) as tmp:
        stage=Path(tmp)
        ws=stage/"workspace"
        # Use the real CLI via explicitly trusted local source. Portable is
        # selected only for known repository-authored fictional fixtures.
        cli=[sys.executable,"-I","-c",
             "import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module('verifier_lab.cli',run_name='__main__')",
             str(root/"src")]
        def run(*args,expected=0):
            return call(cli+["--workspace",str(ws),"--parser-isolation","portable",*args],expected)
        spec=root/"fixtures/tutorial/product-spec.md"
        config=root/"fixtures/tutorial/service-config.json"
        sources=run("import",str(spec),str(config))
        assert [s["source"]["attempt"]["coverage"] for s in sources]==["PARTIALLY_PARSED","PARSED"]
        claim,evidence=(s["source"]["id"] for s in sources)
        cs=run("candidates","--source",claim,"--status","PENDING")["items"]
        keys={"limits.max_upload_kb","limits.retries","timeout.seconds","region","audit.enabled"}
        selected=[c for c in cs if c["fact_key"] in keys]
        assert len(selected)==5
        # This is simulated human approval within the known fictional fixture
        # test only; the production helper has no claim approval endpoint.
        approved=run("approve",*[c["id"] for c in selected])
        result=run("check","--claims",*[a["claim_revision_id"] for a in approved],
                   "--evidence",evidence,expected=1)
        counts={}
        for item in result["findings"]:
            v=item["verdict"]
            counts[v]=counts.get(v,0)+1
        assert result["state"]=="SUCCEEDED"
        assert counts=={"SUPPORTED":3,"CONTRADICTED":1,"INSUFFICIENT_EVIDENCE":1}
        out=stage/"evidence.zip"
        run("export",result["id"],"--output",str(out))
        args=("verify-package","--artifact-root",str(stage),"--relative-zip",out.name)
        one=helper(*args)
        two=helper(*args)
        assert one==two, "Identical bytes/checker output must produce identical receipt"
        assert one["evidence"]["artifact_sha256"]=="sha256:"+hashlib.sha256(out.read_bytes()).hexdigest()
        assert one["data"]["checks_failed"]==0
        tampered=stage/"tampered.zip"
        with zipfile.ZipFile(out) as src,zipfile.ZipFile(tampered,"w") as dst:
            for entry in src.infolist():
                data=src.read(entry)
                if entry.filename=="result.json":
                    data+=b" "
                dst.writestr(entry,data)
        neg=helper("verify-package","--artifact-root",str(stage),"--relative-zip",tampered.name,
                   expected=3,status="REJECTED")
        assert neg["error"]["code"]=="PACKAGE_REJECTED"
        assert neg["evidence"]["artifact_sha256"]!=one["evidence"]["artifact_sha256"]
        traverse=helper("verify-package","--artifact-root",str(stage),"--relative-zip","../escape.zip",
                        expected=2,status="BLOCKED")
        assert traverse["error"]["code"]=="PATH_SCOPE"
        absolute=helper("verify-package","--artifact-root",str(stage),"--relative-zip",str(out),
                        expected=2,status="BLOCKED")
        assert absolute["error"]["code"]=="PATH_SCOPE"
        bad=stage/"bad.zip"
        bad.write_bytes(b"not a zip")
        invalid=helper("verify-package","--artifact-root",str(stage),"--relative-zip",bad.name,
                       expected=2,status="BLOCKED")
        assert invalid["error"]["code"]=="INVALID_ARTIFACT"
        too=stage/"oversize.zip"
        with too.open("wb") as stream:
            stream.truncate(32*1024*1024+1)
        oversize=helper("verify-package","--artifact-root",str(stage),"--relative-zip",too.name,
                        expected=2,status="BLOCKED")
        assert oversize["error"]["code"]=="ARTIFACT_LIMIT"
        print(json.dumps({"test":"DASRE v0.2.0 local helper offline fixture regression",
          "passed":["preflight","actual fixture workflow","receipt digest","repeat deterministic receipt",
                    "artifact hash","tamper rejection","traversal blocked","absolute child blocked",
                    "invalid ZIP blocked","archive size bound"],
          "candidate_count":len(cs),"reviewed_fixture_count":len(approved),"verdicts":counts,
          "checker_checks":one["data"]["checks_total"],"production_parser":"not validated",
          "verified_receipt_id":one["receipt_id"]},sort_keys=True,indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--trusted-source-root",type=Path,required=True)
    args=ap.parse_args()
    main(args.trusted_source_root.resolve(strict=True))

