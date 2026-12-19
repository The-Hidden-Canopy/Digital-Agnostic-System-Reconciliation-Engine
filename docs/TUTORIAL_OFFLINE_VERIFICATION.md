# Tutorial: review claims and verify a package offline

This uses fictional fixtures. The producer runs on the supported Linux target:
Python 3.12+, Bubblewrap, libseccomp2 and enabled user namespaces. Follow the
[quick start](../README.md#quick-start) to install the application and its OS
prerequisites. Keep the default required parser isolation. If it cannot start,
stop; do not change to portable mode for this tutorial.

## 1. Import and review

From the repository root, in Bash, make a fresh location for this run:

```bash
set -e
OUT=$(mktemp -d)
WS="$OUT/workspace"
verifier-lab --workspace "$WS" import \
  fixtures/tutorial/product-spec.md fixtures/tutorial/service-config.json > "$OUT/import.json"
python3 -m json.tool "$OUT/import.json"
```

The first object's `source.id` is the specification; the second is the
configuration. Copy those two IDs from the output:

```bash
SPEC='paste-the-specification-source-id'
CONFIG='paste-the-configuration-source-id'
verifier-lab --workspace "$WS" candidates --source "$SPEC" > "$OUT/candidates.json"
python3 -m json.tool "$OUT/candidates.json"
```

Review the original specification and the candidates. Find the candidate IDs
for `limits.max_upload_kb` and `limits.retries`; copy those IDs below. Approval
is a human decision, not an automatic consequence of extraction. Leave the other
candidates unapproved for this run.

```bash
UPLOAD='paste-the-max-upload-candidate-id'
RETRIES='paste-the-retries-candidate-id'
verifier-lab --workspace "$WS" approve "$UPLOAD" "$RETRIES"
```

## 2. Check and export

```bash
set +e
verifier-lab --workspace "$WS" check --evidence "$CONFIG" > "$OUT/run.json"
code=$?
set -e
printf 'check exit: %s\n' "$code"
test "$code" -eq 1
python3 -m json.tool "$OUT/run.json"
```

Exit 1 means the run completed with a finding needing attention. Confirm the
findings show `limits.max_upload_kb` as `CONTRADICTED` (100 in the spec, 200 in
the configuration) and `limits.retries` as `SUPPORTED` (3 in both). The
claim and witness in the output identify the corresponding finding.
Copy the run's top-level `id` and export it:

```bash
RUN='paste-the-run-id'
verifier-lab --workspace "$WS" export "$RUN" --output "$OUT/tutorial.zip"
cp src/verifier_lab/checker.py "$OUT/checker.py"
printf 'Package and checker: %s\n' "$OUT"
```

## 3. Verify independently

On a separate offline computer with Python 3.12 or newer, obtain `checker.py`
from an independently reviewed copy of this repository, and copy `tutorial.zip`
there by your approved offline transfer method. Use a trusted channel to decide
which checker source and package you intend to inspect. The package itself does
not authenticate its author. From a directory containing only those two files:

```bash
python3 -I checker.py tutorial.zip > checker-result.json
python3 -m json.tool checker-result.json
```

The command exits 0 and reports `"status": "VERIFIED"` for the unchanged
package; a rejected package exits 3. The checker uses only the Python standard
library and does not import the producer. It recomputes the package checks and
re-derives its recorded verdicts. Its `findings` list marks each accepted
finding as `re-derived`; `VERIFIED` does not mean the contradicted
claim was true. Inspect `report.md` inside the package for the findings and
witnesses. See [fixture expectations](../fixtures/README.md) and
[package format](PACKAGE_FORMAT.md).

Verification checks byte consistency and the recorded reasoning. It does not
prove authorship, re-parse every original source for omitted facts, establish
that a PDF text rendition came from the PDF, or verify a human interpretation's
semantic entailment. It is not a legal or compliance opinion. If the offline
computer cannot obtain a trusted checker independently, that trust step remains
unresolved; do not use a checker supplied inside an untrusted package as proof.
