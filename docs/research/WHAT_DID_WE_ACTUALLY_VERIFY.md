# What Did We Actually Verify?

**The computational questions behind DASRE and Elucidary**

Gerron Burford | The Hidden Canopy LLC

Developing computational systems tends to produce questions that are considerably more difficult than the original problems we intended to solve.

A test passes. What did it actually establish?

A checkpoint restores. Did computation resume under equivalent conditions?

A system explains a repository. How much of that explanation can be established from the source?

A verifier produces a finding. Who verifies the verifier?

DASRE and Elucidary provide computational approaches to investigating these questions.

## What happens when two representations of the same system disagree?

Documentation describes one behavior. Configuration describes another. The implementation may describe something else entirely.

Which representation should we trust?

Before resolving that question, we need to establish precisely where the disagreement exists.

DASRE, the Digital Agnostic System Reconciliation Engine, approaches this problem by separating source material, extracted information, reviewed claims and computational findings.

Rather than reconciling discrepancies through assumed authority, it evaluates explicitly defined relationships between claims and evidence.

The methodology is not to determine which document deserves our confidence. It is to establish what the available documents actually support. [Initial workbench implementation](https://github.com/The-Hidden-Canopy/Digital-Agnostic-System-Reconciliation-Engine/commit/15c13f33c24fd24595e1e6b4156f9d4755a14850).

## How do we know what we missed?

A parser successfully processes a document. That does not establish that it understood the entire document.

Unsupported structures, ambiguous declarations, corrupted material and unrecognized syntax can all exist alongside successfully extracted information.

If we only report successful extraction, we create an artificial impression of completeness.

DASRE and Elucidary maintain coverage information alongside their results. Material that could not be processed remains visible.

The resulting methodology is to account for the boundaries of computational observation, rather than treating successful processing as comprehensive understanding.

## What happens when the verifier is wrong?

A verification engine can contain defects. It can apply an inappropriate rule, misinterpret evidence or produce a conclusion that does not follow from its inputs.

Testing a verifier using its own implementation introduces an obvious circularity.

DASRE addresses this through portable evidence packages and a separately implemented checker. The checker reconstructs identities, examines cited evidence and independently derives verdicts within the supported rule set.

Deliberately defective verifiers provide negative controls.

On October 22, 2026, our first mutation-testing campaign identified a defect in DASRE's own temporal reasoning implementation: corrupted evidence was being classified as insufficient evidence rather than invalid evidence. The producer and independent checker were corrected, and a regression test was added.

The campaign documented ten mutation operators, six metamorphic relations and four deliberately incorrect verifier implementations. Its scope was two synthetic base scenarios, not a universal correctness claim. [Campaign implementation and recorded correction](https://github.com/The-Hidden-Canopy/Digital-Agnostic-System-Reconciliation-Engine/commit/82914e90ffe9bff09a2ef265dd1697691f293903).

The distinction mattered. The methodology exposed a problem in the instrument that was supposed to identify problems.

Verification systems should not be exempt from verification.

## Can individually correct components produce an incorrect system?

Consider two computational components that independently pass their respective tests.

One produces a value. Another consumes it.

Do they agree on units, generation, precision, timing and the meaning of that value?

Individual correctness does not establish compositional correctness.

DASRE investigates these relationships through explicit composition obligations, dependency graphs and temporal reasoning. Its recorded composition evaluation compared the independent checker and producer across 500 generated pipelines, within the implemented rules.

The methodology moves verification beyond the component and into the relationships between components. [Implementation status and scope](https://github.com/The-Hidden-Canopy/Digital-Agnostic-System-Reconciliation-Engine/blob/162376d3dc19d4bdebc7cd7f16c0a03943c36a82/docs/STATUS.md).

## Did we actually resume computation?

A computational checkpoint can load successfully without restoring every condition necessary for equivalent execution.

Counters, random state, ordering, pending operations and generation identifiers may all influence subsequent behavior.

The appropriate question is not whether a checkpoint loads.

It is whether continuous, resumed and replayed execution produce equivalent states under the declared conditions.

DASRE implements experiments that examine these execution paths and identify differences at intermediate boundaries. One regression suite compares 40-operation synthetic histories at five checkpoint positions across two seeds. It checks every subsequent step rather than only the final state.

The methodology treats continuity as a relationship that must be demonstrated, rather than a property implied by successful restoration. [Checkpoint and replay experiment](https://github.com/The-Hidden-Canopy/Digital-Agnostic-System-Reconciliation-Engine/blob/162376d3dc19d4bdebc7cd7f16c0a03943c36a82/tests/unit/test_experiments.py).

## When does a correct conclusion stop being correct?

Evidence changes. Implementations change. Rules change.

A previously justified finding may no longer describe the current system.

Deleting the old finding destroys useful history. Retaining it without qualification creates a misleading representation of the present.

DASRE preserves historical findings while identifying when changes to their supporting conditions render them stale.

This introduces a temporal dimension to computational verification.

A conclusion belongs to the conditions under which it was established.

## How much of a program can we understand without executing it?

Software comprehension introduces a different set of difficulties.

A source file contains declarations, expressions, calls and relationships. However, the presence of these structures does not establish every aspect of runtime behavior.

Elucidary emerged from the DASRE codebase as an investigation into source-grounded computational understanding. Its standalone publication records its source lineage to the public DASRE revision [2ebd216](https://github.com/The-Hidden-Canopy/Digital-Agnostic-System-Reconciliation-Engine/commit/2ebd21659535b515de7bda757b4f5d8668934b9f).

It extracts software structures, maps relationships, exposes possible callers and connects explanations to their supporting source.

Established syntactic observations remain distinguishable from inferred relationships. Unsupported and unparsed files are reported explicitly.

This allows us to investigate software without pretending that static observation establishes dynamic behavior. [Elucidary implementation and boundaries](https://github.com/The-Hidden-Canopy/Elucidary/blob/b33f158f23f519580406bc11b54cfc4d799a2606/README.md).

The methodology is particularly relevant to artificial intelligence. An explanation generated by a model should remain distinguishable from the source material supporting it.

## Can computational understanding exist independently of artificial intelligence?

If understanding a repository requires a particular model, provider or subscription, what happens when that dependency changes?

Both projects implement core capabilities that operate without an AI provider.

Artificial intelligence can participate in interpretation and explanation, but it does not need to become the exclusive intermediary between a person and the underlying evidence.

This creates room for intelligence without making computational understanding dependent upon it.

## What remains unanswered?

Neither project eliminates uncertainty.

Independent checking does not establish that every relevant fact was extracted. Static analysis does not prove runtime behavior. Simulated crash recovery does not establish reliability across every physical system.

These are not reasons to abandon the methodologies.

They are the next questions.

Computational research should produce more than working implementations. It should produce increasingly precise questions about why those implementations work, where they fail and what their results actually establish.

DASRE and Elucidary are open-source instruments for pursuing those questions.

**The Hidden Canopy LLC | Open Canopy**

DASRE: https://github.com/The-Hidden-Canopy/Digital-Agnostic-System-Reconciliation-Engine

Elucidary: https://github.com/The-Hidden-Canopy/Elucidary

Licensed under Apache 2.0.
