# Data and setup

## Start offline

The included ClinGen gene-disease and dosage-sensitivity CSVs support local
`dx-clingen` queries. They are fixed snapshots dated 2026-03-30; their digests are
recorded in the release manifest. ClinGen uses CC0 for these public curation data.
See [ClinGen downloads](https://search.clinicalgenome.org/kb/downloads) and
[terms of use](https://clinicalgenome.org/about/terms-of-use/).

An absent record means that the relationship is absent from this snapshot. It
does not establish that a gene cannot cause a disease.

## Acquire OMIM and HPO data

`dx-omim` searches local reference tables. Apply for your own
[OMIM download access](https://omim.org/downloads) before acquiring them.
The repository excludes OMIM tables and credentials.

From the plugin folder (`plugins/liteodyssey/` in a repository download):

```bash
read -r -s -p "OMIM key: " OMIM_API_KEY; echo
export OMIM_API_KEY
bash scripts/liteodyssey setup-omim
unset OMIM_API_KEY

bash scripts/liteodyssey tool dx-omim search --query "difficulty tongue movements"
```

Run this snippet in Bash. Reference acquisition needs Bash, `curl`, network
access, and your approved OMIM credential. It downloads OMIM tables and an HPO
annotation/ontology pair, creates the HPO label mapping, and writes a local
manifest. Refreshing an existing installation archives its previous data.
`LITEODYSSEY_BUILD_TIMEOUT` sets the overall acquisition limit in seconds
(default 900). The build works on Linux and macOS using Python's timeout support.

The managed launcher finds the acquired data on later calls. `OMIM_DATA_DIR`
can select an existing installation. Local `dx-omim` needs no key after
acquisition. Missing data produces a nonzero error. Data from a current download
can differ from the historical digests in `reference-data-frozen.json`.

HPO ontology and annotations have upstream attribution requirements. Cite the
[Human Phenotype Ontology](https://hpo.jax.org/) when using them. Your software
permission does not replace the OMIM or HPO data terms.

## Live tools

| Variable | Purpose |
|---|---|
| `OMIM_API_KEY` | OMIM acquisition and optional disease enrichment in `dx-gene-evidence` |
| `OMIM_DOWNLOAD_KEY` | Acquisition compatibility alias; takes precedence if both OMIM variables are set |
| `OMIM_DATA_DIR` | Local OMIM/HPO installation used by `dx-omim` |
| `GNOMAD_CONSTRAINT_FILE` | Local gnomAD constraint TSV or compressed TSV |
| `LITEODYSSEY_CACHE_DIR` | External cache for Monarch and PubMed responses |
| `LITEODYSSEY_INSTALL_DIR` | Managed Python and default OMIM data location |
| `NCBI_API_KEY`, `PUBMED_API_KEY`, `PUB_MED_API_KEY` | Optional NCBI key aliases |

Monarch and PubMed use cached live responses when available. gnomAD constraint
uses a local table when present and otherwise queries the live service. Optional
OMIM enrichment in `dx-gene-evidence` is skipped when no key is set. Keep local
reference data and caches outside the repository.

Use each source according to its current access and data terms:
[Monarch](https://monarch-app.monarchinitiative.org/Licensing/),
[gnomAD](https://gnomad.broadinstitute.org/policies), and
[NCBI E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25497/).
API availability and returned evidence can change. Preserve query records and
data manifests for any evaluation you report.
