# Example: compare a specification to its config

Inputs: public fictional DASRE `fixtures/tutorial/product-spec.md` and `fixtures/tutorial/service-config.json`.

Reconciliation owner selects only these two files, the workspace, and output location. The agent shows candidates and requests review. The reviewer may select five keys: `limits.max_upload_kb`, `limits.retries`, `timeout.seconds`, `region`, `audit.enabled`.

Expected engine outputs:
- max upload: CONTRADICTED (spec 100, config 200)
- retries: SUPPORTED (3)
- timeout: SUPPORTED (2.50 equals 2.5)
- region: SUPPORTED (eu)
- audit: INSUFFICIENT_EVIDENCE (not present; do not infer false)

Markdown fixture is PARTIALLY_PARSED; JSON is PARSED. The checker can accept the consistency of the exported results while the actual reconciliation still includes one contradiction and one missing fact.

After human review and the checked export, run the local helper with the explicitly approved directory and relative ZIP. It emits a content digest and observed checker status, not document text. A receipt is an observation, not a signature or independent legal endorsement.

If a separate run uses the wrong config, do not conflate artifact hashes. If the package bytes change, the artifact digest and receipt ID change. If the independently checked package is tampered with, report the actual rejection. Do not rewrite the package.
