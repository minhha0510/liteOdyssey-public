# liteOdyssey (Clinical Reasoning Skill)

Clinician-gated diagnostic reasoning skill for rare-disease differential diagnosis from Human Phenotype Ontology (HPO) phenotypes and clinical descriptions.

This directory package ships the portable, script-free **liteOdyssey reasoning policy** for Claude. It guides an 8-phase clinical genetics workflow using **open public genetics databases** (Monarch Initiative, HPO, OMIM, Orphanet, ClinGen, gnomAD, and PubMed) — covering discriminating-feature triage, two-tier ranking, within-family disease disambiguation, mandatory reflective adjudication, same-gene grouping, and explicit uncertainty reporting.

## Benchmark Context

In the full local runtime (pairing this reasoning policy with five dedicated genetics tools across Monarch, OMIM, ClinGen, gnomAD constraint, and PubMed), **liteOdyssey** raised first-rank disease recall across 1,243 public rare-disease cases spanning 722 diseases (`arXiv:2606.16149`):

| Evaluation cohort | Underlying model alone | With liteOdyssey |
|---|---:|---:|
| All public benchmarks (1,243 cases, 722 diseases) | 26.5% | 59.3% |
| LIRICAL benchmark | 35.1% | 58.6% |
| Phenopacket Store | 22.9% | 59.6% |
| Undiagnosed Diseases Network (515 patients) | 16.7% | 20.4% |

## Fuller Local 5-Tool Experience & Links

For faster IC-weighted phenotype ranking, bundled ClinGen dosage/validity snapshots, full OMIM disease-series enumeration, and reproducible benchmark scripts, install the full local Claude Code plugin directly from GitHub:

```text
/plugin install liteodyssey --marketplace minhha0510/liteOdyssey-public
```

- **Full open-source repository (Claude Code & Codex plugin + 5 local tools):** https://github.com/minhha0510/liteOdyssey-public
- **Live workbench and demo trace:** https://liteodyssey.org/
- **Preprint:** https://arxiv.org/abs/2606.16149
- **Plain-language walkthrough:** https://mh-nguyen.cv/writing/ai-agent-rare-disease-diagnosis-liteodyssey/

## Research Scope

Intended for noncommercial academic research, teaching, and evaluation. Outputs require qualified clinical genetics review and are not medical advice or a substitute for professional clinical judgment. See `LICENSE.txt` for full academic research licence terms.
