---
name: liteodyssey
description: Investigate rare-disease differentials from clinical phenotype and HPO-coded findings using the liteOdyssey reasoning policy and evidence tools. Also use for liteOdyssey setup checks and evidence lookup.
---

# liteOdyssey

The plugin root is two directories above this file. Resolve every path below
against that root, including when the plugin is installed in a host cache.

For an installation check, run `bash scripts/liteodyssey doctor` from the plugin
root. It prepares the managed Python environment if needed and tests the bundled
ClinGen data without asking for API keys.

For a case investigation, read the complete
[clinical reasoning policy](../../policy/clinical-reasoning.md) and
[tool-selection guide](../../policy/tool-selection-guide.md), then apply them to
the supplied case. These files own the clinical procedure and judgment. Keep
present, absent, and uncertain findings distinct and request missing information
when it is needed to interpret the case.

Run evidence commands through the managed launcher. For each policy example,
replace `python3 runtime/bin/dx-name` with
`bash scripts/liteodyssey tool dx-name`, keeping its arguments. For example:

```bash
bash scripts/liteodyssey tool dx-monarch pheno2gene --hpo "HP:0001250,HP:0001263" --top 20
bash scripts/liteodyssey tool dx-clingen gene --name MECP2
```

The launcher also supports `dx-omim`, `dx-gene-evidence`, and `dx-pubmed`. It uses
the same five commands described by the policy, without a separate model or
server. A tool failure or unavailable source must remain visible in the evidence
record. For OMIM setup, read [Data and setup](../../docs/DATA_SOURCES.md); each
user acquires those data under their own access terms. Keep keys out of chat.

Return the evidence-grounded differential and uncertainty requested by the user.
Treat it as research decision support requiring qualified clinical review.
For benchmark work, use only assigned diagnostic inputs; assessment files and
prior answers must remain outside the diagnostic context.
