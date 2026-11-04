# Tool Selection Guide

How the dx-* tools relate to each other and when to use which.

**Scope**: this applies to diagnosis both with and without genetic information from the patient
intake. Read what the case provides and adjust accordingly.

## Tool Relationships

```
              PRIMARY RANKING
              ─────────────────
              dx-monarch pheno2gene
              (IC-weighted phenotype → genes)
                       │
                       ▼
         ┌─────────────┴──────────────┐
         │ LLM decides what to call   │
         │ based on intermediate      │
         │ results (ReAct-style)      │
         └─┬──────┬──────┬──────┬─────┘
           │      │      │      │
   DISEASE INFO   │  CONSTRAINT │
   ────────────   │  ──────────  │
   dx-omim gene   │  dx-gene-   dx-clingen gene
   dx-omim search │  evidence     (expert-curated
   dx-omim series │  (gnomAD      dosage + validity)
                  │  pLI/LOEUF)
                  │
   LITERATURE ────┘
   dx-pubmed search
   (Phase 0: recently
    described diseases)
```

## Core Principle: Two-Tier Ranking

**Between different gene families:** Tool outputs (IC scores, OMIM disease fit, ClinGen validity) drive the ranking. Do NOT override a clear tool leader with clinical gestalt. "I feel like it's a different syndrome" is not sufficient.

**Within the same gene/family/phenotypic series:** When candidates share a gene or family and scores are close, use clinical phenotype-fit judgment to disambiguate. Compare OMIM phenotype descriptions against the full patient. This is where family-conditioned OMIM review matters most.

## When to Use What: Decision Rules

### Gene investigation (Phase 2-3)

**Call for top 3-5 candidates:**
- `dx-omim gene --name {GENE}` → which diseases does this gene cause?

**Call together when you need both (they answer different questions):**
- `dx-gene-evidence --genes {GENE}` → statistical constraint (pLI, LOEUF)
- `dx-clingen gene --name {GENE}` → expert-curated dosage sensitivity + gene-disease validity

**Why both?** They answer different questions and often disagree. Population constraint
describes how rarely loss-of-function variants are seen across reference cohorts. Expert
curation describes what the gene-disease relationship and dosage mechanism are known to be.
A disagreement is information about mechanism — for example, a gene that looks strongly
constrained but has little curated haploinsufficiency evidence often acts through
gain-of-function rather than loss. It is not a contradiction to settle by taking whichever
number looks stronger. Neither source is evidence about this patient.

**Rule: absence of a record is not evidence.** A missing constraint value or a missing
curation means that source has nothing to say about the gene, not that the gene is
tolerant or not disease-associated.

**CRITICAL: "Uncurated" ≠ "not a disease gene."** Only 1,680/~20,000 human genes are
curated in ClinGen. If dx-clingen returns `curated: false`, treat this as NEUTRAL —
rank by IC score and OMIM evidence as usual. Do NOT penalize uncurated genes.

### ClinGen gene-disease validity classifications

Use to calibrate how confidently to rank a gene-disease association:

| Classification | What it means | How to use it |
|:---------------|:-------------|:-------------|
| **Definitive** | ≥3 unrelated patients, mechanism understood, replication | High confidence — rank up |
| **Strong** | Nearly definitive, may lack replication | High confidence |
| **Moderate** | 2-3 patients OR strong functional data | Moderate confidence |
| **Limited** | 1 patient or weak functional evidence | Lower confidence — don't dismiss but don't lead with |
| **Disputed** | Experts disagree | Flag uncertainty in reasoning |
| **No Known Relationship** | Gene-disease link disproven | Rank DOWN if this was your only link |

### Disease family enumeration

**When the LLM identifies a disease family in Phase 0:**
```
dx-omim disease-series --query "Joubert syndrome" → 20 genes
```
Then for each gene from the series that appears in Monarch candidates:
```
dx-clingen gene --name {GENE} → validity classification for THIS specific gene-disease link
```
This distinguishes "Definitive" Joubert genes (NPHP1, CC2D2A) from "Limited" ones.

### Independent disease-first retrieval

Do not rely on `dx-monarch pheno2gene` alone to seed the differential.

Use at least one disease-first view in parallel:
- structured phenotype-to-disease annotations when available
- `dx-omim search` with bridge-feature queries
- `dx-omim disease-series` once a syndrome family is recognized

Rules:
- If disease-first retrieval and Monarch disagree, carry both views forward.
- If a disease-first hit unifies phenotype clusters that Monarch split apart, force that syndrome into final adjudication.
- If two independent upstream views converge on the same syndrome family or disease label, treat that as positive support even when one source is sparse.
- Missing OMIM disease prose is not negative evidence on its own. When Monarch and an independent disease-first view agree, keep the candidate alive and adjudicate on phenotype coverage rather than availability of text.
- Disease-first retrieval is especially important when the phenotype has two competing clusters, such as liver plus dysmorphology, immunology plus wound-healing, or vascular plus craniofacial findings.

### Phenotype denoising before retrieval

Before candidate generation:
- collapse exact or near-duplicate broad terms
- preserve bridge terms that connect organ systems
- avoid letting repeated broad NDD terms dominate query construction

This is not the same as deleting information. It is a retrieval-time weighting step so syndrome-defining terms stay visible.

### Focused-subset Monarch rescue

Use a second `dx-monarch pheno2gene` pass on a focused subset of 3-5 high-specificity HPO terms when:
- the case has >=10 observed HPO terms and spans multiple organ systems
- the full-pass shortlist looks like a generic broad-NDD or broad-syndromic cluster
- a same-family or same-series disease split depends on a few discriminating terms

Rules:
- The focused subset is a rescue view, not a replacement view.
- Final candidates are the union of the full-pass Monarch genes, focused-pass Monarch genes, disease-series genes, and OMIM keyword hits.
- Do not build the subset from only broad terms like `seizure`, `intellectual disability`, or `hypotonia`.
- If the focused pass yields a unique exact or near-exact match, force that candidate into final adjudication.
- If the focused subset is dominated by one narrow visual cluster, such as mostly craniofacial or mostly distal-limb terms, use it to rescue candidates but not to auto-promote them over a broader multisystem incumbent.
- If the disagreement is within the same disease family or same immediate workup class, the focused pass should usually force comparison, not force a ranking flip.
- If the disagreement is mainly a same-family or same-series subtype split, the focused-pass candidate must preserve broader syndrome coverage before it can displace the full-pass incumbent.

### OMIM subcommand selection

| Question | Tool | NOT this |
|----------|------|----------|
| What diseases does gene X cause? | `dx-omim gene --name X` | `dx-omim search --query X` (may find unrelated entries) |
| What genes cause disease family Y? | `dx-omim disease-series --query Y` | `dx-omim search --query Y` (lists entries, doesn't enumerate genes) |
| What phenotypes does disease Z have? | `dx-monarch` gene_to_phenotypes | `dx-omim search` (no clinical phenotype detail) |
| General keyword search | `dx-omim search --query "symptoms"` | Only when Monarch didn't find candidates |

**OMIM search capabilities (updated 2026-04-07):**
- `dx-omim search` uses **three-source scored merge**: mimTitles (word-bag match), morbidmap (disease name match), and HPO annotations (IC-weighted phenotype match). Word ORDER is irrelevant — "oculocutaneous albinism" matches "Albinism, oculocutaneous" automatically.
- `dx-omim search` works for phenotype keyword queries (e.g., "shawl scrotum", "seizure hypotonia microcephaly") via the HPO annotation layer. Multi-source agreement (title + morbidmap + HPO) produces higher scores.
- `dx-omim disease-series` uses word-bag matching with progressive relaxation. Query "hereditary spastic paraplegia" → 91 genes. Does NOT require exact OMIM series naming.
- Output includes `search_diagnostics` with source availability and hit counts — never fails silently.

**OMIM search limitations:**
- Some diseases use eponyms rather than descriptive names (e.g., PLP1 → "Pelizaeus-Merzbacher disease", not "hypomyelinating leukodystrophy 1"). Use `dx-omim gene --name PLP1` for eponym-named diseases.
- Single-letter disease subtypes (Fanconi anemia group A vs B) cannot be distinguished by search. Use `dx-omim gene --name FANCA` for subtype-level lookup.

Use OMIM to enrich and disambiguate candidates, not to erase candidates that already have strong cross-source phenotype support.

### Family-conditioned OMIM review

When a plausible disease family is identified (from Phase 0 gestalt, disease-series enumeration, or convergent upstream evidence), do a **systematic within-family comparison**:

1. Run `dx-omim disease-series --query "family"` to get all known members
2. For each member whose gene appears in the candidate pool, run `dx-omim gene --name "GENE"` to read the phenotype entry
3. Compare each member's phenotype description against the **full** case, not just the most striking or discriminating feature
4. Rank family members by phenotype fit to the whole patient:
   - Which member explains the most features?
   - Which member uniquely accounts for hallmark features?
   - Which member explains bridge features connecting phenotype clusters?
5. Do NOT default to the most prevalent or best-known family member

This step is critical because the main current bottleneck is within-family ranking: the correct family often surfaces, but the wrong member gets ranked #1 due to prevalence bias or generic-label familiarity.

**Same-gene grouping:** When `dx-omim gene` shows one gene mapping to multiple OMIM diseases (e.g., MITF → WS2A + Tietz + COMMAD), adjudicate between those entries using phenotype fit and rank them consecutively in the output. Do NOT interleave diseases from other genes between same-gene entries.

### PubMed Case Reports (`dx-pubmed search`)

PubMed is your connection to evidence that hasn't yet reached the curated databases.
It's most valuable at the moments when you feel genuine doubt — when OMIM and Monarch
have given you their best answers but something doesn't quite fit.

**When to reach for PubMed:**

1. **Phase 0 — No clear disease family from OMIM/Monarch.** The most discriminating
   features don't match anything in the curated databases. PubMed may surface recently
   described diseases or phenotypic expansions.
   → `dx-pubmed search --query "specific_feature1 AND specific_feature2" --abstracts`

2. **Phase 6 — Unexplained feature in your top candidate.** Your #1 looks right but
   one feature doesn't fit. Before accepting that gap, check if the literature
   connects that feature to an alternative candidate.
   → `dx-pubmed search --query "[unexplained feature] [gene OR disease family]" --abstracts`

3. **Phase 6 — Within-family tie you can't break from OMIM alone.** Multiple family
   members match equally on tool evidence. PubMed case reports of this specific
   symptom combination may reveal which subtype is actually reported with this
   presentation.
   → `dx-pubmed search --query "[family name] [discriminating feature1] [feature2]" --abstracts`

4. **LOW confidence — candidates tied on broad features.** When IC scores are flat
   and you're about to pick by prevalence default, PubMed may have case reports that
   discriminate where curated annotations cannot.
   → `dx-pubmed search --query "[feature combination] gene" --abstracts`

**Query construction tips:**
- Use 2-3 specific terms, not the full phenotype (too many terms = zero results)
- Combine the unexplained/discriminating feature with the disease family or gene name
- Use `--abstracts` to read context, not just titles
- If exact phrase search returns zero, drop the quotes and broaden slightly
- **Guard against confirmation bias:** Don't only search "[your gene] [feature]" —
  also search for the features alone ("[feature1] [feature2]") without naming your
  candidate. If you only search with your gene in the query, you'll find that gene's
  literature but miss alternatives. A confirming search that also finds your candidate
  when you DON'T name it is much stronger evidence.

### Cases that arrive with variant data

When the intake includes variant data, narrow the candidate space before phenotype
matching: drop common and low-quality calls, then establish zygosity and inheritance.
The reasoning rules for that stage are in `clinical-reasoning.md`. The commands for
that stage sit outside this package, which is phenotype-first.

### Sparse phenotype cases (≤3 HPO terms)

When the patient has very few HPO terms, tool usefulness changes:
- **dx-monarch pheno2gene**: IC scores will be flat (all candidates tied). Low value.
- **dx-omim search**: Becomes PRIMARY — keyword search for symptom combinations may identify the disease family when Monarch can't discriminate.
- **dx-clingen batch**: Still useful — can quickly flag which of the tied candidates have Definitive gene-disease links.
- **dx-gene-evidence**: Low value as tiebreaker when all candidates look similar.
- **Phase 0 clinical intuition**: Most important — the LLM's disease family hypothesis is the main differentiator.

**Ranking rule:** when the sparse terms are specific, prefer the candidate that covers more of the decisive listed features. Do not let a tiny IC edge, focused-rescue nudge, or stronger constraint profile override a more complete sparse-pattern match.

### Breadth-over-specificity safeguard

When two candidates compete and one is driven mostly by one rare feature while the other
explains the broader multisystem syndrome:
- do not auto-promote the rare-feature candidate
- carry both candidates into final adjudication
- prefer the candidate that preserves overall syndrome coherence unless the high-specificity feature clearly rules the broader candidate out

This safeguard is especially important for:
- broad congenital-anomaly syndromes
- hypotonia-seizure-neurodevelopmental syndromes
- same-gene or same-series phenotype-label splits

### Hallmark-anchor safeguard

When a case includes a canonical hallmark or bridge pattern among the highest-specificity terms:
- let that anchored syndrome identity outweigh nominal search rank
- prefer candidates that preserve the hallmark plus the broader syndrome
- do not let a mechanistically adjacent or visually narrower candidate win unless it clearly explains the hallmark better

This is especially important for:
- same-family immunodeficiency splits
- cholestatic syndromes with syndromic bridge features
- prenatal bone-fragility subtype decisions

## Reading tool output

Each command documents its own fields; read them from the tool rather than from a table
here, which goes stale as the underlying databases change. Four habits carry across all
five commands:

- Prefer specificity over count. A gene matching a few rare, discriminating features is a
  stronger candidate than one matching many common features.
- Prefer agreement across independent sources over a strong signal from a single one.
- Match inheritance, not just the gene. A dominant presentation set against a recessive
  OMIM entry usually means the wrong entry for that gene, not a weak match.
- Treat a missing record as missing. No curation, no constraint value, and no literature
  hit are silence, not evidence against a candidate.
