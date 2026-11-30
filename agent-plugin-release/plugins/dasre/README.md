# DASRE Verification Laboratory plugin

Free, Apache-2.0 Claude Code and Codex skills for The Hidden Canopy's public DASRE tool. The plugin contains workflow instructions only; it has no hosted MCP endpoint, private implementation, background hook, telemetry, license check, or bundled credentials. It calls the existing local DASRE CLI, which must be installed separately. It does not cause an assistant platform itself to become offline.

## Prerequisites

Use a trusted installation of public DASRE from the [repository](https://github.com/The-Hidden-Canopy/Digital-Agnostic-System-Reconciliation-Engine). The application is a working local project, not yet a certified release. This plugin was checked against public commit `38a06a8506919906d2c9066520255baf275242e3`.

Use Python 3.12 or greater. For importing real documents, use the supported isolated Linux parser with Bubblewrap, libseccomp2, and user namespaces enabled; the parser fails closed if its boundary cannot start. From the inspected DASRE source, a user who chooses to install the prerequisites can set up a virtual environment and install the application, following the source README:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install ".[pdf]"
verifier-lab --help
```

The PDF dependency is optional. The independent package checker can operate without PDF parsing. Portable parser mode is only for explicitly trusted development inputs and is never a fallback.

## Install for local testing

From the DASRE checkout root, after the user has chosen to install:

- Claude Code: `claude --plugin-dir ./plugins/dasre` for an ephemeral plugin session. Or use the root marketplace with `claude plugin marketplace add .`, then `claude plugin install dasre@dasre-local`.
- Codex: use the root repository's `.agents/plugins/marketplace.json`; the plugin source is `./plugins/dasre`. Open the checkout as a project, choose the DASRE entry from the local Plugins Directory source, and install. Alternatively add this repository as a local marketplace via `codex plugin marketplace add <checkout-path>`, then use the Plugins Directory to install. Check the installed host's CLI help first.

Both skills require a local execution context with the installed `verifier-lab` on PATH. A skills-only plugin does not automatically deploy the CLI to hosted environments.

Suggested checks:
- Compare a user-selected Markdown specification with a separate JSON configuration.
- List candidates, wait for explicit human approval, then check only the approved claims and export a new evidence ZIP.
- Verify an existing export without changing it.

## Privacy and review

The DASRE portion processes data locally. The assistant host may receive tool output; read its privacy documentation and use a suitable environment for sensitive records. No automated import of unrelated paths. Keep parser isolation required, keep untrusted text inert, require human approval before claims are approved/rejected, and distinguish evidence agreement from truth or legal certification. See the source project's README, status and security documentation.

Public plugin directory listings require host review, account/organization permissions, and accurate listing/brand metadata. No directory submission, publication, or verified listing is represented by this package. Do not submit until the owner reviews the exact package, license, app behavior, and listing terms.

Apache-2.0; see LICENSE. The Open Canopy Contract remains applicable.

## v0.2.0 tools and receipts

This version adds a local Python helper, versioned typed input/output contracts, deterministic receipt IDs, bounded archive snapshots, and negative-control regression tests. See [tool contracts](contracts/TOOLS.md), [input schema](contracts/helper-input-v1.schema.json), [receipt schema](contracts/receipt-v1.schema.json), and [worked fictional example](examples/reconciliation.md).

From the installed plugin package root, use the Python interpreter in which you installed DASRE:

```text
python scripts/dasre_local.py preflight
python scripts/dasre_local.py verify-package --artifact-root "<explicitly approved local directory>" --relative-zip "<selected ZIP name>"
```

The helper's `READY` means it observed the CLI interface, not that document parser isolation passed. Import permissions and explicit human claim review remain in the normal DASRE workflow. The helper verifies a read-only ZIP snapshot and reports hashes and observed status without source text. No MCP service, cloud login, hooks, commercial entitlement, automatic installation or approval endpoint is included.

The v0.2.0 package is still a review candidate, not a published listing. For regression details and tested limits, see [tests](tests/README.md).

## v0.3.0 interoperability

The free plugin now supports the shared Hidden Canopy data-only interoperability envelope. Its common capability manifest lists `evidence.validate` for receipt metadata exported from Foundry, Cartographer, VANTA Public Core and Elucidary. See [the common contract](interop/INTEROPERABILITY.md), [handoff schema](interop/handoff.schema.json) and [common receipt schema](interop/receipt.schema.json).

This is a bounded local Python helper and a new installable workflow skill, not a hosted MCP service. An admitted producer metadata claim is not an independent verification of the underlying artifact. An optional producer aggregate receipt can be checked for exact canonical content/ID matching; this still does not establish source truth, authorship, or runtime behavior. The retained native DASRE v0.2 workflows and receipt contract remain separate and unchanged.

