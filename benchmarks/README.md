# Test cases and scoring

The repository includes 873 HPO-coded inputs derived from Phenopacket Store and
identifier-only answer files. Upstream BSD-3-Clause terms apply to those data;
see [notices](../THIRD_PARTY_NOTICES.md). Inputs contain phenotype terms, counts,
and age/sex where provided. Answers contain only `case_id` and the primary
`disease_id`.

| Component | Inputs | Answers | Cases |
|---|---|---|---:|
| Mapped | `inputs/phenopacket_mapped_150.json` | `assessment/truth/phenopacket_mapped_150.json` | 150 |
| Unmapped | `inputs/phenopacket_unmapped_150.json` | `assessment/truth/phenopacket_unmapped_150.json` | 150 |
| Extension | `inputs/phenopacket_extension_573.json` | `assessment/truth/phenopacket_extension_573.json` | 573 |

`datasets.json` identifies the subsets and their provenance limits. Case IDs in
some sets are nonconsecutive: select IDs directly from the files.
The synthetic example elsewhere in the repository uses artificial
answer labels to exercise the scorer.

## Export one diagnostic input

From the repository root:

```bash
bash benchmarks/run.sh prepare_case.py \
  --inputs benchmarks/inputs/phenopacket_mapped_150.json \
  --case-id PM_001 \
  --output ../test-run/diagnostic/inputs/case.json
```

The exporter reads only the input file and refuses to overwrite an existing
output. Copy `policy/` and `runtime/` into the diagnostic area and provide
separately acquired reference data as needed. Expose only that area to your
model. Keep this checkout, answer files, and the scorer outside its sandbox.
See [Reproducibility](../docs/REPRODUCIBILITY.md) for the execution boundary.

## Record predictions

Save a JSON array with one entry per selected case. The array below shows the
format using an artificial example:

```json
[
  {"case_id": "SYNTHETIC_001", "ranked_diseases": ["TEST:ALPHA", "TEST:BETA"]}
]
```

Use disease identifiers such as `OMIM:123456` for real cases. Rank order is array
order. For a failed case, use an empty `ranked_diseases` array and a nonempty
`error` string. Disease names and narrative reasoning can be kept in a separate
record; the scorer reads the three fields `case_id`, `ranked_diseases`, and
optional `error`.

## Score a complete set

After freezing the model's predictions, run outside its diagnostic environment:

```bash
bash benchmarks/run.sh score_predictions.py \
  --inputs benchmarks/inputs/phenopacket_mapped_150.json \
  --truth benchmarks/assessment/truth/phenopacket_mapped_150.json \
  --predictions ../test-run/predictions.json \
  --k 1 5 > ../test-run/scores.json
```

The scorer requires an exact case-ID match and rejects duplicate or unexpected
records and duplicate ranked identifiers. Missing predictions cause an error by
default; `--allow-missing` explicitly counts them as misses in the full input
denominator. Explicit failures also count as misses. Names, genes, synonyms,
and phenotypic similarity do not count as identifier matches.

Normalization trims whitespace, uppercases namespace prefixes, maps `MIM:` to
`OMIM:`, and interprets a bare six-digit string as an OMIM identifier. It does not
map between different identifier systems. In particular, an ORPHA prediction
does not match an OMIM answer merely because both identify the same disease.

## Other permitted datasets

The input validator and scorer accept the same JSON formats for your own
permitted datasets, including an independently obtained LIRICAL-370 copy.
The LIRICAL cases are not redistributed here. Consult
[RareBench](https://huggingface.co/datasets/chenxz/RareBench) and
[LIRICAL](https://github.com/TheJacksonLaboratory/LIRICAL) for access and terms.
The underlying software and redistributed benchmark data have distinct source
histories; verify the terms applicable to the copy you use.
