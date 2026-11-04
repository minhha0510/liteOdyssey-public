# Command-line use

The managed launcher prepares Python automatically. Run it from the repository
root, or use an absolute path to the launcher:

```bash
bash plugins/liteodyssey/scripts/liteodyssey doctor
bash plugins/liteodyssey/scripts/liteodyssey tool dx-clingen gene --name MECP2
bash plugins/liteodyssey/scripts/liteodyssey tool dx-monarch pheno2gene \
  --hpo "HP:0001250,HP:0001263" --top 20
```

| Command | Use | Access |
|---|---|---|
| `dx-monarch` | HPO lookup and phenotype-to-gene retrieval | Live service, no key |
| `dx-omim` | Gene, disease, phenotype-phrase and disease-family search | User-acquired OMIM/HPO data |
| `dx-clingen` | Curated gene-disease and dosage evidence | Bundled snapshot, offline |
| `dx-gene-evidence` | Gene-constraint evidence | Local gnomAD table or live service |
| `dx-pubmed` | Targeted literature retrieval | Live NCBI service, key optional |

Each command supports `--help`. Successful commands print JSON. Errors return a
nonzero status or an explicit error field, depending on the tool.

## Optional OMIM setup

Obtain your own [OMIM access](https://omim.org/downloads), then enter the key
locally in Bash:

```bash
read -r -s -p "OMIM key: " OMIM_API_KEY; echo
export OMIM_API_KEY
bash plugins/liteodyssey/scripts/liteodyssey setup-omim
unset OMIM_API_KEY
```

The launcher stores reference data outside the plugin and finds them on later
calls. `OMIM_DATA_DIR` can select an existing installation. See
[Data and setup](DATA_SOURCES.md) for file requirements and upstream terms.

Setup uses a separate user data directory and leaves shell profiles unchanged.
`LITEODYSSEY_INSTALL_DIR` selects another location when needed.
