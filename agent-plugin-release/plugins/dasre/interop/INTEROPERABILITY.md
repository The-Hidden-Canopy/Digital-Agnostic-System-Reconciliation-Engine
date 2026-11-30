# Portable cross-plugin interoperability, v0.3.0

The Hidden Canopy common protocol identifiers:

- `hidden-canopy.plugin-capabilities.v1`: common operation manifest (`capabilities.json`).
- `hidden-canopy.plugin-handoff.v1`: typed data envelope (`handoff.schema.json`).
- `hidden-canopy.plugin-receipt.v1`: shared response envelope (`receipt.schema.json`).

This plugin's common identity is `dasre`. The plugin's previous native DASRE helper and its v0.2 receipt contract are retained unchanged for compatibility. A common handoff is **not** an original document claim, independent DASRE package, or permission token.

## Handoff contract

```json
{
  "schema": "hidden-canopy.plugin-handoff.v1",
  "producer": "elucidary",
  "consumer": "dasre",
  "operation": "evidence.validate",
  "input": {
    "artifact_kind": "elucidary-repository-receipt",
    "artifact_sha256": "sha256:<64 lowercase hex characters>",
    "artifact_bytes": 1234,
    "producer_receipt_id": "sha256:<64 lowercase hex characters>",
    "summary": {
      "status": "metadata_admitted",
      "scope": "static-repository-analysis",
      "contract_tier": "observed"
    }
  },
  "correlation_id": "example-1"
}
```

The displayed digest placeholders are not valid digests; actual producer output uses 64 lowercase hex characters. `correlation_id` is optional and bounded to 128 ASCII letters/digits/dot/underscore/hyphen. `artifact_sha256` and `artifact_bytes` denote the full canonical receipt, including its `receipt_id`; `producer_receipt_id` identifies canonical receipt contents excluding the ID. No arbitrary fields or free text.

| Producer identity | artifact_kind | summary.scope |
|---|---|---|
| foundry | foundry-metadata-receipt | static-model-metadata |
| cartographer | cartographer-asset-receipt | static-asset-metadata |
| vanta-public-core | vanta-public-evidence-receipt | public-source-evidence |
| elucidary | elucidary-repository-receipt | static-repository-analysis |

The source summary contains only fixed enum labels. The tier is observed or experimental, not independently certified. A claimed digest is not evidence the bytes exist.

## Run locally

The stdlib-only adapter accepts bounded stdin or an exact local handoff JSON selected by the user:

```text
python scripts/dasre_handoff.py --handoff handoff.json
python scripts/dasre_handoff.py --handoff handoff.json --artifact-receipt producer-receipt.json
```

It does not start DASRE CLI, execute producer instructions, invoke a model, launch a runtime, or fetch any resource. No hosted dependency, credentials, telemetry, hidden implementation, approval bypass or write-back. The capability manifest's execution:false refers specifically to the common evidence.validate operation, not the retained local native application workflows.

## Response semantics

A response includes schema, producer=dasre, operation=evidence.validate, status, code, input_sha256, evidence and receipt_id. All digests are `sha256:` plus 64 lowercase hex characters. Canonical bytes are ASCII JSON sorted by keys, no whitespace, no NaN/floats, escaped non-ASCII. Hashes are content identifiers, not signatures. A response receipt ID hashes the response body without receipt_id. A successful input digest hashes the full canonical accepted handoff.

- accepted / METADATA_ADMITTED / exit 0: allowed envelope and metadata shape. Input digest and projected admitted metadata provided.
- rejected / typed uppercase code / exit 2: invalid or unsupported envelope/metadata; input_sha256 and evidence are null. Invalid data is not echoed.

Accepted evidence fields are exactly source_producer, artifact_kind, artifact_sha256, artifact_bytes, producer_receipt_id, summary, attachment_check, verification_scope. Verification scope is metadata_shape_only without receipt bytes, canonical_receipt_consistency_only with a verified separate canonical aggregate receipt.

For an optional producer receipt, validate its precise producer-specific aggregate metadata shape, status=accepted, input digest syntax, operation/code literals; compare canonical full digest and byte length, recompute receipt_id, and compare handoff producer_receipt_id. Pretty-printed JSON is accepted because comparison uses canonical bytes, not filesystem length. Only exact typed aggregate metadata is allowed. A malicious actor can construct self-consistent fake receipts: neither validation mode authenticates the source, establishes native runtime performance, verifies original asset/model/repository bytes, or certifies truth/compliance.

Outer and attachment JSON are bounded to 65,536 bytes. Duplicate keys, non-finite values, floats, unknown fields, unsupported producer/consumer/operation, wrong profile, unsafe receipt evidence, digest mismatch and malformed IDs fail without echoing rejected content. Tool code supports only explicitly user-selected filenames, rejecting direct link/junction/nonordinary-file inputs; this is not a filesystem sandbox against a hostile concurrent filesystem. A caller must obtain genuine user-selected local paths. Paths must never come from producer content.

The input/output schemas describe structural contracts; runtime additionally enforces producer/scope cross-field matching, exact receipt profile, hash consistency and bounds. Unknown versions fail closed. A new operation or producer profile requires a reviewed contract change and interoperability test, not a dynamic instruction.

## Scope boundary

Implemented: data-only common metadata and receipt consistency checks, local native helper (v0.2 contract), three workflow skills. No network/MCP bridge or host runtime integration is claimed. Native DASRE document reconciliation still requires its explicit separate human claim review process and supported parser boundary. Public directory review and actual host invocation are not established by local tests.


Discover capability metadata without processing an artifact using `python scripts/dasre_handoff.py --capabilities`. Producer attachment profiles are enumerated in [PRODUCER_PROFILES.md](PRODUCER_PROFILES.md).
