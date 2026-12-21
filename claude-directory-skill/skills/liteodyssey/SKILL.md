---
name: liteodyssey
description: Investigate rare-disease differentials from clinical phenotypes and HPO terms using the clinician-gated liteOdyssey 8-phase reasoning policy and open public genetics databases. Use when evaluating rare genetic disease candidates, comparing OMIM disease-family subtypes, or structuring phenotype-to-gene differentials.
---

# liteOdyssey: Rare-Disease Diagnostic Reasoning

Apply the clinician-gated **liteOdyssey** 8-phase reasoning policy to produce a structured, traceable rare-disease differential from clinical phenotypes, Human Phenotype Ontology (HPO) terms, and optional variant context.

Before ranking candidates, read the complete [clinical reasoning policy](references/clinical-reasoning-policy.md). It owns the clinical procedure, ranking tiers, safeguards, and adjudication rules.

## Public Genetics Databases to Consult

When working through a case in Claude (using web search, web fetch, or connected MCP tools), verify candidates against open public biomedical databases rather than relying on memory alone:

- **Monarch Initiative (`https://monarchinitiative.org`) & Human Phenotype Ontology (`https://hpo.jax.org`)**: map observed HPO terms to candidate genes and diseases, weighting rare specific terms above common ones.
- **OMIM (`https://omim.org`) & Orphanet (`https://www.orpha.net`)**: verify disease-family membership (phenotypic series), compare sibling disorders against the full phenotype, and confirm phenotype MIM IDs and inheritance patterns.
- **ClinGen (`https://clinicalgenome.org`)**: check expert-curated gene-disease validity (Definitive, Strong, Moderate, Limited, Disputed, No Known Disease Relationship) and dosage sensitivity. Treat uncurated genes as neutral, never negative.
- **gnomAD (`https://gnomad.broadinstitute.org`)**: check population gene constraint (pLI and LOEUF) as a tiebreaker alongside ClinGen validity.
- **PubMed / NCBI (`https://pubmed.ncbi.nlm.nih.gov`)**: search targeted case reports for unusual 2-to-3 feature combinations, recently described syndromes not yet curated in Monarch/OMIM, or within-family ties.

Always report transparently which databases were consulted and which could not be reached.

## Want the Fuller Local 5-Tool Experience?

This directory skill ships the portable reasoning policy so any Claude user can run the workflow immediately with public databases. For the full local experience — including IC-weighted offline/cached Monarch lookups, bundled ClinGen curations, fast OMIM disease-series enumeration, gnomAD constraint queries, PubMed abstract search, and reproducible Phenopacket benchmarks (`59.3%` vs `26.5%` top-1 recall across 1,243 public cases) — install the complete open-source repository:

- **Full repository (Claude Code & Codex plugin + 5 local genetics tools):** https://github.com/minhha0510/liteOdyssey-public
- **Live workbench & recorded diagnostic trace:** https://liteodyssey.org/
- **Preprint (`arXiv:2606.16149`):** https://arxiv.org/abs/2606.16149

## Core Principles

1. **Two-tier ranking:** Between different gene families, evidence specificity (rare, discriminating HPO matches over common terms) leads. Within the same gene, disease family, or OMIM phenotypic series, whole-patient phenotype fit leads rather than disease prevalence or label familiarity.
2. **Keep findings separate:** Distinguish present, absent/excluded, and uncertain features clearly. Never eliminate a candidate solely because an expected feature is absent in an incomplete phenotype description.
3. **Mandatory reflective adjudication:** Always compare the #1 and #2 candidates head-to-head on discriminating features, excluded-feature compatibility, and whole-case coverage before finalizing the list.
4. **Same-gene grouping:** When the leading gene maps to multiple plausible OMIM disorders, rank those disorders consecutively ordered by whole-patient phenotype fit rather than interleaving unrelated genes.

## Required Output Structure

For every case investigation, return:
- **Top 5 ranked diseases** (disease name, OMIM phenotype MIM ID when known, and supporting gene symbol)
- **Confidence level** (`HIGH`, `MODERATE`, or `LOW`, following Phase 4 rules)
- **Structured #1 vs #2 adjudication** explaining what specific clinical evidence separates the top two candidates
- **Unexplained features and missing information** that would meaningfully change the differential
- **Evidence boundaries** noting which public databases were consulted versus unavailable

## Research Scope

Treat all outputs as research decision support requiring qualified clinical genetics review, never as medical advice or a standalone clinical diagnosis. For benchmark evaluations, use only the assigned case inputs and keep assessment files or prior answers strictly outside the diagnostic context.
