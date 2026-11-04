# liteOdyssey

A natural-language policy for rare-disease investigation, with five phenotype
evidence tools. Install it in Codex or Claude Code, then ask it to review a case.

## Install

Download **liteOdyssey.zip** (or GitHub's **Code → Download ZIP**), extract it into a permanent folder,
and open a terminal in the folder containing `install.sh`. You need Codex or
Claude Code already installed and signed in. On Windows, run these commands
inside WSL, with your chosen app's CLI installed there. macOS and Linux use
their usual terminal.

Keep the extracted folder in place: the local plugin uses it after installation.

For **Codex**:

```bash
bash install.sh codex
```

For **Claude Code**:

```bash
bash install.sh claude
```

The installer prepares Python and dependencies, checks the bundled ClinGen
data, and installs the plugin. First setup needs internet access. No API key is
needed for installation.

## Use

Start a new chat in your chosen app and ask:

> Use liteOdyssey to review this case.

Provide the observed and absent phenotype findings, including HPO terms when
available. Your host model reads the complete policy and uses the evidence
tools. To check setup, ask: “Use liteOdyssey to check my installation.”

The policy is readable on its own:

- [Clinical reasoning](policy/clinical-reasoning.md)
- [Tool selection](policy/tool-selection-guide.md)

ClinGen works offline. Monarch, gnomAD, and PubMed use live services. OMIM
lookups require your own approved data access; configure that when needed using
[Data and setup](docs/DATA_SOURCES.md). The package provides research decision
support requiring qualified clinical interpretation.

## Test and explore

```bash
bash test.sh
```

This runs the offline software tests and checks formatting and matching case
identifiers in the 873 public Phenopacket cases.
[Benchmark instructions](benchmarks/README.md) explain input export and
scoring. The installed plugin excludes cases and answers, so ordinary use starts
with the case you provide.

For direct tool use, see [Command-line use](docs/COMMAND_LINE.md).
[Reproducibility](docs/REPRODUCIBILITY.md) explains how to record a new evaluation.
Your existing app account supplies the language model.

## Cite this work

If you use liteOdyssey in your research, please cite:

Nguyen, M.-H., et al. (2026). [Teaching agentic AI to generalize expert diagnostic
reasoning in rare diseases](https://arxiv.org/abs/2606.16149). arXiv:2606.16149.

[CITATION.cff](CITATION.cff) supplies the paper's full author list and DOI for
GitHub's **Cite this repository** feature. Please also cite the upstream data
and evidence sources used in your analysis.

## Licence

Free for noncommercial academic research under [LICENSE](LICENSE).
Commercial use, packaging, products, and services require separate written
permission. Contact ha.m.nguyen@vanderbilt.edu.

Upstream data retain their own terms; see [notices](THIRD_PARTY_NOTICES.md).
