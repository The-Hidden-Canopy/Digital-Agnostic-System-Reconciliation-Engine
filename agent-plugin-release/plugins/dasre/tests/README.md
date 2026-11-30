# Regression instructions

Use Python 3.12+ and the exact inspected public source checkout (or supply a locally installed DASRE runtime separately). The tests intentionally use only public fictional tutorial artifacts. No network, installation, external subject programs or real user documents. Execute:

```text
python tests/test_local_helper.py --trusted-source-root <public-dasre-checkout>
```

The test creates disposable temporary workspaces and explicitly uses portable mode solely for trusted fictional fixtures on non-Linux hosts. That option is not the plugin production path. Tests report observed counts, hash identity, tamper rejection, traversal rejection, invalid ZIP classification and no fallback. They do not establish Linux Bubblewrap readiness or marketplace approval.
## Observed Windows test result

- Python 3.12.10; upstream source 38a06a8506919906d2c9066520255baf275242e3.
- 10 named regression assertions passed: preflight, actual fixture workflow, receipt digest, repeat deterministic receipt, artifact hash, tamper rejection, traversal blocked, absolute child blocked, invalid ZIP blocked, archive size bound.
- 7 candidates; 5 fixture-only simulated review approvals; 3 supported, 1 contradicted, 1 insufficient evidence.
- Independent checker: 62 checks; all passed on original package. Modified result JSON caused actual checker rejection.
- Windows parser isolation not certified; portable mode selected explicitly only for the fictional fixture test.
- First test under the unusually deep sandbox temporary path failed in the upstream check stage; placing the disposable test directory under the short package-parent path completed successfully. No parser fallback or product workaround added.

## v0.3.0 common interoperability regression

```text
python tests/test_handoff.py
```

22 synthetic test groups passed: metadata-only/canonical-attachment success and deterministic repeat for all four producer profiles; unsupported version, wrong consumer/operation/producer, unknown fields, wrong kind, invalid size, correlation and summary; duplicate/floating/non-finite JSON and size bounds; canonical attachment digest, own ID, unknown evidence field and null-attachment negatives.

Actual producer CLI interoperability also passed for Foundry's safe model-metadata handoff and Elucidary's real scanner over fictional repository input. Both metadata-only and canonical producer attachment checks succeeded. The Foundry altered producer operation negative control rejected; Elucidary independently validated both returned receipts. No live model inference or production repository/customer data was processed. The native v0.2.0 checker tests remain separate.

Additional actual cross-CLI evidence: Cartographer's fictional OBJ-to-PLY conversion/reimport produced a canonical aggregate receipt admitted by DASRE; VANTA Public Core's actual source-contract inspection produced a canonical aggregate receipt admitted by DASRE. All four actual producers therefore exercised the canonical-receipt attachment path, alongside the synthetic profile tests. The receipt hashes do not establish source authenticity or render/model performance.

The Draft 2020-12 JSON Schema metaschema check and validation of ten concrete common-capability/accepted-and-rejected receipt/handoff instances passed using an already available validation library; this library is not a runtime dependency. Claude's strict plugin validator passed.
