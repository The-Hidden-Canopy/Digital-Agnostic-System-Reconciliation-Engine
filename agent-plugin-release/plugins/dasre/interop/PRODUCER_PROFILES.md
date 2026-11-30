# v1 admitted producer receipt profiles

The optional attachment MUST be exactly the common receipt envelope:
`schema, producer, operation, status, code, input_sha256, evidence, receipt_id`.
`schema=hidden-canopy.plugin-receipt.v1`, `status=accepted`, and both digests use the sha256: prefix and 64 hex digits. The common handoff identifies the same producer and the canonical attachment digest, canonical byte count and receipt ID.

The following evidence payloads are allowlists. Every listed field is required; unknown fields reject. No filenames, local paths, command-line arguments, credentials, source strings, model weights, asset contents or arbitrary descriptive text are accepted. Counts are integers, not booleans. Enum values do not prove source behavior.

## foundry

operation=model.preflight; code=METADATA_ADMITTED.

- scope=static-model-metadata
- model: exact keys model_contract_id and tier. hf_gpt2_native_v1 and ida_lattice_native_v1 have tier observed; generic_moe_native_v1 has tier experimental. Tier must match handoff summary.
- profile: null or exact object {profile_id:cuda-local,backend:cuda,channel:stable,basis:"bundled public declaration"}. Other unsupported/disabled profile values reject.
- format: null or exact fields mode=base_model|resume, basis="user-supplied metadata projection; no files inspected".
- limitation: exact public producer contract sentence: "Static metadata only. No tensor, file, hardware, execution, inference, training, authority, or promotion attestation."

## cartographer

operation=asset.metadata.describe; code=ASSET_RECEIPT_ACCEPTED.

- artifact_kind=cartographer-asset-receipt
- scope=static-asset-metadata
- contract_tier=observed|experimental (matches handoff)
- workflow=preflight|demo|validate|convert|prepare|inspect
- input_count, output_count: 0..256
- step_count: 1..16

## vanta-public-core

operation=public.evidence.describe; code=PUBLIC_EVIDENCE_ACCEPTED.

- artifact_kind=vanta-public-evidence-receipt
- scope=public-source-evidence
- contract_tier=observed|experimental (matches handoff)
- workflow=verify_source_snapshot|verify_license_delivery|inventory_public_packages|inspect_headless_example_contract|inspect_public_sdk_contract|inspect_headless_example_output
- evidence_kind=verification|manifest_metadata|source_contract_inspection|documented_interface_inspection|caller_supplied_output

## elucidary

operation=repository.scan.summary; code=STATIC_EVIDENCE_RECORDED.

- scanner_version: three numeric dotted version components, each 1..3 decimal digits.
- files_inspected: 0..200; node_count: 0..600; edge_count, static_edges, inferred_edges: 0..3000.
- static_edges + inferred_edges must equal edge_count.
- warning_count: 0..400; unsupported_files: 0..1000000.
- coverage_lower_bound, graph_edge_cap_reached, graph_item_cap_reached: booleans.

Attachment consistency establishes only canonical receipt bytes and shape. Upstream original source authenticity and performance are independent concerns.
