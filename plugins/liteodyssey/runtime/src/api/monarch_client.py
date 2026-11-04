"""
Monarch Initiative API v3 client.

Queries the Monarch knowledge graph for disease-gene-phenotype associations.
Integrates OMIM, ORPHANET, HPO, ClinVar, and model organism databases.

API docs: https://api-v3.monarchinitiative.org/v3/docs
"""

from collections import defaultdict
from typing import Any, Dict, List, Optional

import re
import requests
import time

from src.api.base_client import BaseAPIClient


class MonarchClient(BaseAPIClient):
    """Client for the Monarch Initiative API v3."""

    api_name = "monarch"
    base_url = "https://api-v3.monarchinitiative.org/v3/api"

    def __init__(self, cache_dir: Optional[str] = None, **kwargs):
        super().__init__(
            cache_dir=cache_dir,
            rate_limit_per_sec=5.0,
            max_retries=3,
            timeout_sec=30,
            **kwargs
        )

    def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Any:
        url = f"{self.base_url}/{endpoint}"
        resp = requests.get(
            url,
            params=params,
            headers={"Accept": "application/json"},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    # ── HPO term search ──────────────────────────────────────────────

    def search_hpo(self, query: str, limit: int = 20) -> List[Dict]:
        """Search HPO terms by name, or resolve an HPO ID directly.

        If query matches HP:\d{7} pattern, resolves via entity endpoint.
        Otherwise performs text search. Returns list of {id, name}.
        """
        # Route HPO IDs to entity lookup (not text search)
        stripped = query.strip()
        if re.match(r'^HP:\d{7}$', stripped):
            try:
                entity = self.get_entity(stripped)
                return [{
                    "id": entity.get("id", stripped),
                    "name": entity.get("name", ""),
                    "definition": entity.get("description", ""),
                }]
            except Exception:
                return []

        data = self.query("search", {
            "q": query,
            "category": "biolink:PhenotypicFeature",
            "limit": limit,
        })
        results = []
        for item in data.get("items", []):
            hpo_id = item.get("id", "")
            if hpo_id.startswith("HP:"):
                results.append({
                    "id": hpo_id,
                    "name": item.get("name", ""),
                })
        return results

    # ── Phenotype-to-gene ranking ────────────────────────────────────

    def phenotype_to_genes(
        self,
        hpo_ids: List[str],
        per_term_limit: int = 500,
        max_seconds: Optional[float] = None,
        return_diagnostics: bool = False,
    ) -> Any:
        """Find genes whose phenotypes match the given HPO terms.

        For each HPO term, queries Monarch for associated human genes.
        Ranks genes by IC-weighted score: matches on rare/specific HPO terms
        (few annotated genes) count more than matches on broad terms (many genes).

        IC score = sum(1/n_genes for each matched term). A match on a term with
        3 annotated genes (weight=0.33) is worth 100x more than a match on a term
        with 400 genes (weight=0.0025).

        Returns list of {gene_id, gene_name, matching_count, total_query,
        overlap_ratio, ic_score, matching_hpo, term_specificity},
        sorted by ic_score descending.
        """
        start_time = time.monotonic()
        gene_hits = defaultdict(lambda: {"name": "", "hpo_matches": set()})
        term_gene_counts = {}  # HPO term → number of human genes annotated
        queried_hpo = []
        failed_hpo = []
        skipped_hpo = []
        timed_out = False

        for index, hpo_id in enumerate(hpo_ids):
            if max_seconds is not None and time.monotonic() - start_time >= max_seconds:
                timed_out = True
                skipped_hpo = hpo_ids[index:]
                break

            try:
                data = self.query("association", {
                    "object": hpo_id,
                    "subject_category": "biolink:Gene",
                    "subject_taxon": "NCBITaxon:9606",
                    "limit": per_term_limit,
                })
                queried_hpo.append(hpo_id)
            except Exception as exc:
                failed_hpo.append({"hpo_id": hpo_id, "error": str(exc)})
                continue

            # Use the API's total count for IC weighting — reflects the true
            # number of gene associations, not the capped per_term_limit.
            # Closure-based matching inflates counts (HP:0001250 Seizure = 3000+),
            # but relative differences still discriminate specific vs broad terms.
            api_total = data.get("total", 0)

            for item in data.get("items", []):
                gene_id = item.get("subject", "")
                gene_name = item.get("subject_label", "")
                taxon = item.get("subject_taxon_label", "")
                if gene_id and taxon == "Homo sapiens":
                    gene_hits[gene_id]["name"] = gene_name
                    gene_hits[gene_id]["hpo_matches"].add(hpo_id)

            term_gene_counts[hpo_id] = max(api_total, 1)  # avoid div by zero

        total = len(hpo_ids)
        results = []
        for gene_id, info in gene_hits.items():
            matched = info["hpo_matches"]
            # IC-weighted score: rare term matches count more
            ic_score = sum(1.0 / term_gene_counts[hpo] for hpo in matched)
            results.append({
                "gene_id": gene_id,
                "gene_name": info["name"],
                "matching_count": len(matched),
                "total_query": total,
                "overlap_ratio": round(len(matched) / total, 3) if total else 0,
                "ic_score": round(ic_score, 4),
                "matching_hpo": sorted(matched),
                "term_specificity": {hpo: term_gene_counts[hpo] for hpo in matched},
            })

        results.sort(key=lambda x: (-x["ic_score"], -x["matching_count"], x["gene_name"]))
        if not return_diagnostics:
            return results

        diagnostics = {
            "timeout_seconds": max_seconds,
            "elapsed_seconds": round(time.monotonic() - start_time, 3),
            "timed_out": timed_out,
            "queried_hpo_count": len(queried_hpo),
            "failed_hpo_count": len(failed_hpo),
            "skipped_hpo_count": len(skipped_hpo),
            "queried_hpo": queried_hpo,
            "failed_hpo": failed_hpo,
            "skipped_hpo": skipped_hpo,
        }
        return results, diagnostics

    # ── Gene symbol → CURIE resolution ─────────────────────────────

    def _resolve_gene_id(self, gene_id: str) -> str:
        """Resolve a bare gene symbol to an HGNC CURIE if needed.

        The Monarch association API requires CURIE-format identifiers
        (e.g., 'HGNC:9390'), not bare symbols (e.g., 'RERE').
        """
        if ":" in gene_id:
            return gene_id  # already a CURIE

        try:
            data = self.query("search", {
                "q": gene_id,
                "category": "biolink:Gene",
                "taxon": "NCBITaxon:9606",
                "limit": 5,
            })
            for item in data.get("items", []):
                curie = item.get("id", "")
                name = item.get("name", "").upper()
                # Match exact symbol (case-insensitive)
                if curie.startswith("HGNC:") and name == gene_id.upper():
                    return curie
            # If no exact match, try the first HGNC result
            for item in data.get("items", []):
                curie = item.get("id", "")
                if curie.startswith("HGNC:"):
                    return curie
        except Exception:
            pass

        return gene_id  # fall through with original if resolution fails

    # ── Gene-to-disease ──────────────────────────────────────────────

    def gene_to_diseases(self, gene_id: str, limit: int = 100) -> List[Dict]:
        """Get diseases associated with a gene.

        gene_id: HGNC ID (e.g., 'HGNC:1100') or gene symbol (e.g., 'RERE').
        Bare symbols are auto-resolved to HGNC CURIEs via Monarch search.
        Returns list of {disease_id, disease_name}.
        """
        resolved = self._resolve_gene_id(gene_id)
        data = self.query("association", {
            "subject": resolved,
            "object_category": "biolink:Disease",
            "limit": limit,
        })
        results = []
        for item in data.get("items", []):
            results.append({
                "disease_id": item.get("object", ""),
                "disease_name": item.get("object_label", ""),
            })
        return results

    # ── Gene-to-phenotypes ───────────────────────────────────────────

    def gene_to_phenotypes(self, gene_id: str, limit: int = 100) -> List[Dict]:
        """Get phenotypes associated with a gene."""
        resolved = self._resolve_gene_id(gene_id)
        data = self.query("association", {
            "subject": resolved,
            "predicate": "biolink:has_phenotype",
            "limit": limit,
        })
        results = []
        for item in data.get("items", []):
            results.append({
                "hpo_id": item.get("object", ""),
                "hpo_name": item.get("object_label", ""),
            })
        return results

    # ── Disease-to-phenotypes ────────────────────────────────────────

    def disease_to_phenotypes(self, disease_id: str, limit: int = 100) -> List[Dict]:
        """Get HPO phenotypes for a disease.

        disease_id: OMIM:NNNNNN, MONDO:NNNNNNN, or ORPHANET:NNN
        """
        data = self.query("association", {
            "subject": disease_id,
            "predicate": "biolink:has_phenotype",
            "limit": limit,
        })
        results = []
        for item in data.get("items", []):
            results.append({
                "hpo_id": item.get("object", ""),
                "hpo_name": item.get("object_label", ""),
            })
        return results

    # ── Entity lookup ────────────────────────────────────────────────

    def get_entity(self, entity_id: str) -> Dict:
        """Get info about any Monarch entity (gene, disease, phenotype)."""
        return self.query(f"entity/{entity_id}", {})
