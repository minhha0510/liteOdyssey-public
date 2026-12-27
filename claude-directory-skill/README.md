# liteOdyssey (Clinical Reasoning Skill)

Clinician-gated diagnostic reasoning skill for rare-disease differential diagnosis from Human Phenotype Ontology (HPO) phenotypes and clinical descriptions.

This directory package ships the self-contained, script-free **liteOdyssey 8-phase reasoning policy** for Claude. It structures rare-disease differential diagnosis around discriminating-feature triage, two-tier ranking, within-family disease disambiguation (OMIM and Orphanet phenotypic series), ClinGen gene-disease validity and gnomAD constraint calibration, mandatory reflective adjudication, same-gene grouping, and explicit uncertainty reporting.

This skill operates purely on the clinical information provided in the conversation and any tools the user already has enabled in Claude. It contains no scripts or network connectors and does not send user data to external services.

## Benchmark Context

In the liteOdyssey evaluation framework (pairing this reasoning policy with local genetics lookup tools across Monarch, OMIM, ClinGen, gnomAD constraint, and PubMed), **liteOdyssey** raised first-rank disease recall across 1,243 public rare-disease cases spanning 722 diseases (`arXiv:2606.16149`):

| Evaluation cohort | Underlying model alone | With liteOdyssey |
|---|---:|---:|
| All public benchmarks (1,243 cases, 722 diseases) | 26.5% | 59.3% |
| LIRICAL benchmark | 35.1% | 58.6% |
| Phenopacket Store | 22.9% | 59.6% |
| Undiagnosed Diseases Network (515 patients) | 16.7% | 20.4% |

## Project References

- **Preprint (`arXiv:2606.16149`):** https://arxiv.org/abs/2606.16149
- **Live workbench and recorded diagnostic trace:** https://liteodyssey.org/
- **Open-source research repository and benchmark code:** https://github.com/minhha0510/liteOdyssey-public
- **Plain-language walkthrough:** https://mh-nguyen.cv/writing/ai-agent-rare-disease-diagnosis-liteodyssey/

## Research Scope

Intended for noncommercial academic research, teaching, and evaluation. Outputs require qualified clinical genetics review and are not medical advice or a substitute for professional clinical judgment. See `LICENSE.txt` for full academic research licence terms.
