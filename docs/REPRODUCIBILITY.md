# Reproducibility

This repository is a starting point for a new evaluation of the released policy
and tools. Live evidence services and hosted models change over time. Record the
following before running a model:

- the release manifest and both policy file digests;
- the selected input file and exact case IDs;
- the model provider, exact model identifier, inference settings, and tool interface;
- the acquired reference-data manifest and any local constraint-table version;
- the permitted services, timeout, retry policy, and execution limits; and
- the prediction schema, scorer version, metric, and handling of failures.

The included ClinGen files and public phenotype inputs are fixed by digest.
`reference-data-frozen.json` records historical local reference-data expectations;
it grants no rights to obtain or redistribute the excluded OMIM files.

## Separate diagnosis and assessment

Prepare each diagnostic run outside this checkout. Its working directory should
contain only the assigned phenotype input, the two policy files, evidence tools,
permitted reference data, and an output directory. For example:

```text
run/
  diagnostic/
    inputs/
    policy/
    runtime/
    outputs/
  assessment/
    truth/
    scores/
```

Mount or expose only `diagnostic/` to the model. Use read-only inputs, tools, and
reference data, with `outputs/` as its writable directory. `assessment/` must be
inaccessible. Use a fresh model context and expose only the five evidence tools.
The full repository contains answer files, so a fresh chat inside this checkout
does not by itself establish an isolated evaluation.

Keep credentials in the tool process environment. Record retrieval failures and
retain failed cases in the declared evaluation denominator. Freeze predictions
before assessment; run the scorer in a separate process with access to truth.

## Understand the supplied metric

The scorer compares ranked identifiers with each case's primary `disease_id`.
It reports correct counts, the full input denominator, R@k, missing predictions,
explicit errors, per-case ranks, and digests of the consumed files. It does not
perform name matching, gene scoring, synonym expansion, or model-based grading.

A complete historical replication also needs the exact historical model
settings, outputs, service responses, assessment mappings, and original scoring
rules. Those materials are not part of this tools-and-test-cases release.
Describe a run using current evidence or models as a new evaluation.
