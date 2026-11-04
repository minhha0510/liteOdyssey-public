# Third-party data and software

The project licence covers original liteOdyssey work. It does not replace
the following upstream permissions, attribution, or access terms.

| Component | Terms | Attribution and source |
|---|---|---|
| Phenopacket-derived benchmark inputs and assessment identifiers | BSD-3-Clause | Copyright 2022 Monarch Initiative; [upstream source](https://github.com/monarch-initiative/phenopacket-store) and [included licence](licenses/phenopacket-store-BSD-3-Clause.txt) |
| ClinGen validity and dosage CSVs | CC0 1.0 | Clinical Genome Resource, snapshot file date 2026-03-30; [downloads](https://search.clinicalgenome.org/kb/downloads), [terms](https://clinicalgenome.org/docs/terms-of-use/) |
| HPO terminology and acquired annotations | Upstream HPO terms and attribution | Human Phenotype Ontology Consortium; [HPO](https://hpo.jax.org/) |
| OMIM reference tables and optional API enrichment | Personal access and OMIM terms | Acquired directly by each user from [OMIM](https://omim.org/downloads); bulk data are excluded |
| Python `requests` dependency | Apache-2.0 | Installed separately from [Requests](https://requests.readthedocs.io/); its own licence applies |
| Monarch, gnomAD, and PubMed services | Each provider's access and data terms | See [Data and setup](docs/DATA_SOURCES.md) |

The Phenopacket subsets preserve the prepared diagnostic HPO inputs. Assessment
files retain only the primary disease identifier paired with the benchmark case
identifier. Their original patient and source-file labels, narrative disease
names, alternate identifiers, and historical model outputs are excluded.

Cite Danis et al., *A corpus of GA4GH phenopackets: Case-level phenotyping for
genomic diagnostics and discovery*, HGG Advances 6(1), 100371 (2025),
[doi:10.1016/j.xhgg.2024.100371](https://doi.org/10.1016/j.xhgg.2024.100371).
The original Phenopacket Store release tag was not recorded in the prepared
subset metadata. `benchmarks/datasets.json` and the release manifest identify
the exact derived files supplied here.

The source data remain available under their own licences, including where those
licences permit commercial reuse. Restrictions on commercial use of the original
liteOdyssey code and policy do not impose new restrictions on the upstream data.
