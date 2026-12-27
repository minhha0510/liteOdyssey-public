---
name: liteodyssey
description: Investigate rare-disease differentials from clinical phenotypes and HPO terms using the clinician-gated liteOdyssey 8-phase reasoning policy. Use when evaluating rare genetic disease candidates, comparing OMIM disease-family subtypes, or structuring phenotype-to-gene differentials.
---

# liteOdyssey: Rare-Disease Diagnostic Reasoning

Apply the clinician-gated **liteOdyssey** 8-phase reasoning policy to produce a structured, traceable rare-disease differential from clinical phenotypes, Human Phenotype Ontology (HPO) terms, and optional variant context.

Before ranking candidates, read the complete [clinical reasoning policy](references/clinical-reasoning-policy.md). It owns the clinical procedure, ranking tiers, safeguards, and adjudication rules.

## Evidence Grounding and Data Handling

This skill is a self-contained reasoning framework and does not send user data to external services.

- Reason from the phenotypes, HPO terms, variant annotations, and database excerpts supplied in the conversation, alongside any read-only biomedical reference tools the user already has enabled in their session.
- If the user has search or genetics tools enabled and asks to verify a candidate, query only de-identified HPO terms, gene symbols, or disease names; never include patient identifiers or protected health information.
- Structure evidence around five standard clinical genetics reference dimensions:
  - **HPO / Monarch specificity:** weight rare, discriminating HPO phenotypes above common broad terms.
  - **OMIM & Orphanet disease families:** enumerate sibling disorders within the relevant phenotypic series and confirm phenotype MIM IDs and inheritance patterns when known.
  - **ClinGen gene-disease validity:** distinguish Definitive/Strong curations from Moderate, Limited, Disputed, or No Known Disease Relationship; treat uncurated genes as neutral, never negative.
  - **gnomAD gene constraint:** use pLI and LOEUF as secondary tiebreakers alongside validity, accounting for loss-of-function versus gain-of-function mechanisms.
  - **Clinical literature:** consider published case reports for unusual 2-to-3 feature combinations, recently described syndromes, or within-family ties.
- Always state transparently which facts were verified from user-provided data or enabled session tools versus recalled from general medical knowledge, and flag uncertain IDs or unverified details explicitly.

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
- **Evidence boundaries** noting which findings came from provided case inputs or enabled tools versus general clinical knowledge

## Research Scope

Based on the liteOdyssey clinical reasoning framework (`arXiv:2606.16149`). Treat all outputs as research decision support requiring qualified clinical genetics review, never as medical advice or a standalone clinical diagnosis. For benchmark evaluations, use only the assigned case inputs and keep assessment files or prior answers strictly outside the diagnostic context.
