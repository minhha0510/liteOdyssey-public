"""
gnomAD client for population frequency and gene constraint data.

Gene-level constraint lookups prefer a pinned local constraint file when present.
This removes the network dependency for `dx-gene-evidence` and the gene-evidence
path while preserving the existing public API.

Variant-frequency lookups remain GraphQL-backed.

Operational note:
- The first run against only the raw constraint TSV can take ~20 seconds because
  the client has to build a compact gene index.
- Treat the sibling `*.gene_constraint_index.json` file as part of deployment.
- If the constraint TSV is replaced or updated, regenerate the sibling index once
  before subsequent runs. Stale indexes are ignored automatically by source metadata.
"""

from __future__ import annotations

import csv
import gzip
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

import requests

from src.api.base_client import BaseAPIClient
from src.core.errors import APIResponseError


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class GnomADClient(BaseAPIClient):
    """Client for gnomAD data sources."""

    api_name = "gnomad"
    base_url = "https://gnomad.broadinstitute.org/api"

    _CONSTRAINT_ENV_VAR = "GNOMAD_CONSTRAINT_FILE"
    _LOCAL_CONSTRAINT_CANDIDATES = (
        Path("gnomAD/gnomad.v4.1.1.constraint_metrics.tsv.bgz"),
        Path("gnomAD/gnomad.v4.1.constraint_metrics.tsv"),
        Path("Data/gnomad/constraint/gnomad.v4.1.1.constraint_metrics.tsv.bgz"),
        Path("Data/gnomad/constraint/gnomad.v4.1.constraint_metrics.tsv"),
    )
    _PROTEIN_CODING_TYPES = {"NA", "protein_coding"}

    def __init__(self, constraint_file: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.constraint_file = self._resolve_constraint_file(constraint_file)
        self._constraint_index: Optional[Dict[str, Dict[str, Any]]] = None

    def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Any:
        """Make GraphQL request to gnomAD."""
        query = params.get("query", "")
        variables = params.get("variables", {})

        response = requests.post(
            self.base_url,
            json={"query": query, "variables": variables},
            timeout=self.timeout,
            headers={"Content-Type": "application/json"},
        )
        response.raise_for_status()

        data = response.json()
        if "errors" in data:
            raise APIResponseError(
                f"gnomAD GraphQL error: {data['errors']}",
                context={"errors": data["errors"]},
            )

        return data.get("data", {})

    def _resolve_constraint_file(self, explicit_path: Optional[str]) -> Optional[Path]:
        """Resolve the pinned local constraint file if one is available."""
        if explicit_path:
            path = Path(explicit_path)
            return path if path.exists() else None

        env_path = os.environ.get(self._CONSTRAINT_ENV_VAR)
        if env_path:
            path = Path(env_path)
            return path if path.exists() else None

        for relative in self._LOCAL_CONSTRAINT_CANDIDATES:
            candidate = PROJECT_ROOT / relative
            if candidate.exists():
                return candidate

        return None

    @staticmethod
    def _as_bool(raw: str) -> bool:
        return str(raw).strip().lower() == "true"

    @staticmethod
    def _as_float(raw: str) -> Optional[float]:
        text = str(raw or "").strip()
        if not text or text.upper() == "NA":
            return None
        return float(text)

    @staticmethod
    def _as_int(raw: str) -> Optional[int]:
        value = GnomADClient._as_float(raw)
        return None if value is None else int(value)

    def _prebuilt_constraint_index_path(self) -> Optional[Path]:
        """Shared deployment index stored beside the downloaded gnomAD TSV."""
        if not self.constraint_file:
            return None

        return self.constraint_file.parent / (
            f"{self.constraint_file.name}.gene_constraint_index.json"
        )

    def _cache_constraint_index_path(self) -> Optional[Path]:
        if not self.cache_dir or not self.constraint_file:
            return None

        return self.cache_dir / f"{self.constraint_file.name}.gene_constraint_index.json"

    def _constraint_cache_paths(self) -> list[Path]:
        candidates: list[Path] = []
        for candidate in (
            self._prebuilt_constraint_index_path(),
            self._cache_constraint_index_path(),
        ):
            if candidate is not None and candidate not in candidates:
                candidates.append(candidate)
        return candidates

    def _constraint_cache_path(self) -> Optional[Path]:
        """Backwards-compatible single cache path accessor."""
        paths = self._constraint_cache_paths()
        return paths[0] if paths else None

    def _load_cached_constraint_index(self) -> Optional[Dict[str, Dict[str, Any]]]:
        if self.constraint_file is None:
            return None

        try:
            stat = self.constraint_file.stat()
        except OSError:
            return None

        for cache_path in self._constraint_cache_paths():
            if not cache_path.exists():
                continue

            try:
                with open(cache_path, encoding="utf-8") as handle:
                    payload = json.load(handle)
            except (OSError, json.JSONDecodeError):
                continue

            source_meta = payload.get("_source", {})
            if (
                source_meta.get("path") != str(self.constraint_file)
                or source_meta.get("size") != stat.st_size
                or source_meta.get("mtime_ns") != stat.st_mtime_ns
            ):
                continue

            genes = payload.get("genes")
            if isinstance(genes, dict):
                return genes

        return None

    def _write_cached_constraint_index(self, genes: Dict[str, Dict[str, Any]]) -> None:
        if self.constraint_file is None:
            return

        stat = self.constraint_file.stat()
        payload = {
            "_source": {
                "path": str(self.constraint_file),
                "size": stat.st_size,
                "mtime_ns": stat.st_mtime_ns,
            },
            "genes": genes,
        }

        for cache_path in self._constraint_cache_paths():
            try:
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(
                    "w",
                    encoding="utf-8",
                    dir=cache_path.parent,
                    prefix=f"{cache_path.name}.",
                    suffix=".tmp",
                    delete=False,
                ) as handle:
                    json.dump(payload, handle, separators=(",", ":"), sort_keys=True)
                    tmp_path = Path(handle.name)
                os.replace(tmp_path, cache_path)
            except OSError:
                continue

    def _constraint_row_priority(self, row: Dict[str, str]) -> tuple[int, int, int, int, int, int]:
        """Score transcript rows so one stable representative is chosen per gene."""
        transcript = str(row.get("transcript", ""))
        transcript_type = str(row.get("transcript_type", ""))

        return (
            1 if self._as_float(row.get("lof.pLI", "")) is not None else 0,
            1 if self._as_bool(row.get("canonical", "")) and self._as_bool(row.get("mane_select", "")) else 0,
            1 if self._as_bool(row.get("canonical", "")) else 0,
            1 if self._as_bool(row.get("mane_select", "")) else 0,
            1 if transcript_type in self._PROTEIN_CODING_TYPES else 0,
            1 if transcript.startswith("NM_") else 0,
        )

    def _build_constraint_index(self) -> Dict[str, Dict[str, Any]]:
        if self.constraint_file is None:
            return {}

        if self.constraint_file.suffix in {".gz", ".bgz"}:
            opener = gzip.open
        else:
            opener = open

        best_by_gene: Dict[str, tuple[tuple[int, int, int, int, int, int], Dict[str, Any]]] = {}

        with opener(self.constraint_file, "rt", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            for row in reader:
                gene = str(row.get("gene", "")).strip().upper()
                if not gene:
                    continue

                priority = self._constraint_row_priority(row)
                normalized = {
                    "gene_symbol": str(row.get("gene", "")).strip(),
                    "gene_id": str(row.get("gene_id", "")).strip() or None,
                    "pli": self._as_float(row.get("lof.pLI", "")),
                    "pLI": self._as_float(row.get("lof.pLI", "")),
                    "loeuf": self._as_float(row.get("lof.oe_ci.upper", "")),
                    "oe_lof": self._as_float(row.get("lof.oe", "")),
                    "oe_mis": self._as_float(row.get("mis.oe", "")),
                    "exp_lof": self._as_float(row.get("lof.exp", "")),
                    "obs_lof": self._as_int(row.get("lof.obs", "")),
                    "missense_z": self._as_float(row.get("mis.z_score", "")),
                }

                current = best_by_gene.get(gene)
                if current is None or priority > current[0]:
                    best_by_gene[gene] = (priority, normalized)

        return {gene: value for gene, (_, value) in best_by_gene.items()}

    def _constraint_index_data(self) -> Dict[str, Dict[str, Any]]:
        if self._constraint_index is not None:
            return self._constraint_index

        cached = self._load_cached_constraint_index()
        if cached is not None:
            self._constraint_index = cached
            return cached

        built = self._build_constraint_index()
        self._constraint_index = built
        if built:
            self._write_cached_constraint_index(built)
        return built

    def ensure_local_constraint_index(self) -> Optional[Dict[str, Any]]:
        """
        Ensure the local gene-constraint index exists.

        Why this exists:
        - the raw gnomAD TSV takes ~20s to condense on first use
        - prebuilding the index keeps dx-gene-evidence fast and avoids cold-start timeouts
        - rerun once after replacing or updating the constraint TSV
        """
        if self.constraint_file is None:
            return None

        genes = self._constraint_index_data()
        if not genes:
            return None

        # Refresh both the shared sibling index and the cache-dir copy so future
        # runs can start fast even if one location was missing.
        self._write_cached_constraint_index(genes)

        return {
            "constraint_file": str(self.constraint_file),
            "gene_count": len(genes),
            "prebuilt_index": (
                str(self._prebuilt_constraint_index_path())
                if self._prebuilt_constraint_index_path() is not None
                else None
            ),
            "cache_index": (
                str(self._cache_constraint_index_path())
                if self._cache_constraint_index_path() is not None
                else None
            ),
        }

    def _get_local_gene_constraints(self, gene_symbol: str) -> Optional[Dict[str, Any]]:
        if self.constraint_file is None:
            return None

        gene = str(gene_symbol or "").strip().upper()
        if not gene:
            return None

        return self._constraint_index_data().get(gene)

    def get_gene_constraints(self, gene_symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get constraint scores for a gene.

        Returns:
            Dict with pLI, LOEUF, missense Z, etc.
        """
        local = self._get_local_gene_constraints(gene_symbol)
        if local is not None:
            return local

        query = """
        query GeneConstraints($geneSymbol: String!) {
            gene(gene_symbol: $geneSymbol, reference_genome: GRCh38) {
                gene_id
                symbol
                gnomad_constraint {
                    pLI
                    oe_lof
                    oe_lof_upper
                    oe_mis
                    exp_lof
                    obs_lof
                }
            }
        }
        """

        try:
            result = self.query(
                "",
                {
                    "query": query,
                    "variables": {"geneSymbol": gene_symbol},
                },
            )

            gene_data = result.get("gene")
            if not gene_data:
                return None

            constraints = gene_data.get("gnomad_constraint") or {}
            pli = constraints.get("pLI")
            return {
                "gene_symbol": gene_data.get("symbol"),
                "gene_id": gene_data.get("gene_id"),
                "pli": pli,
                "pLI": pli,
                "loeuf": constraints.get("oe_lof_upper"),
                "oe_lof": constraints.get("oe_lof"),
                "oe_mis": constraints.get("oe_mis"),
                "exp_lof": constraints.get("exp_lof"),
                "obs_lof": constraints.get("obs_lof"),
                "missense_z": None,
            }

        except APIResponseError:
            return None

    def get_variant_frequency(
        self,
        chrom: str,
        pos: int,
        ref: str,
        alt: str,
        dataset: str = "gnomad_r4",
    ) -> Optional[Dict[str, Any]]:
        """
        Get allele frequency for a specific variant.

        Args:
            chrom: Chromosome (without 'chr' prefix)
            pos: Position
            ref: Reference allele
            alt: Alternate allele
            dataset: gnomAD dataset version

        Returns:
            Dict with AF, AC, AN, homozygote count
        """
        chrom = chrom.replace("chr", "")

        query = """
        query VariantFrequency($variantId: String!, $dataset: DatasetId!) {
            variant(variantId: $variantId, dataset: $dataset) {
                variant_id
                genome {
                    ac
                    an
                    af
                    homozygote_count
                }
                exome {
                    ac
                    an
                    af
                    homozygote_count
                }
            }
        }
        """

        variant_id = f"{chrom}-{pos}-{ref}-{alt}"

        try:
            result = self.query(
                "",
                {
                    "query": query,
                    "variables": {"variantId": variant_id, "dataset": dataset},
                },
            )

            variant_data = result.get("variant")
            if not variant_data:
                return None

            freq_data = variant_data.get("exome") or variant_data.get("genome") or {}

            return {
                "variant_id": variant_data.get("variant_id"),
                "af": freq_data.get("af"),
                "ac": freq_data.get("ac"),
                "an": freq_data.get("an"),
                "homozygote_count": freq_data.get("homozygote_count"),
            }

        except APIResponseError:
            return None

    def is_lof_intolerant(self, gene_symbol: str, pli_threshold: float = 0.9) -> bool:
        """Check if a gene is loss-of-function intolerant."""
        constraints = self.get_gene_constraints(gene_symbol)
        if constraints:
            pli = constraints.get("pli")
            if pli is None:
                pli = constraints.get("pLI")
            if pli is not None:
                return pli >= pli_threshold
        return False
