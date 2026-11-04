"""
OMIM API client for gene-disease associations.

OMIM (Online Mendelian Inheritance in Man) provides curated gene-disease
relationships and inheritance patterns.
"""

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests

from src.api.base_client import BaseAPIClient
from src.core.errors import APIError


_OMIM_KEY_RE = re.compile(r"^[A-Za-z0-9]{10,128}$")
_RICH_TEXT_MARKERS = ("{\\rtf", "\\rtf", "<html", "<!doctype html")


def sanitize_omim_api_key(raw_key: str = None) -> Optional[str]:
    """Return a plain OMIM API key, or None for env-file/RTF/HTML content."""
    if raw_key is None:
        return None

    text = str(raw_key).strip()
    if not text:
        return None

    lowered = text[:256].lower()
    if any(marker in lowered for marker in _RICH_TEXT_MARKERS):
        return None

    for line in text.splitlines():
        line = line.strip().strip("\"'")
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if line.startswith("API Key:"):
            line = line.split(":", 1)[1].strip()
        elif "=" in line and not line.startswith("http"):
            key_name, key_value = line.split("=", 1)
            if key_name.strip() in {"OMIM_API_KEY", "apiKey", "api_key", "omim_api_key"}:
                line = key_value.strip()
        line = line.strip().strip("\"'")
        if _OMIM_KEY_RE.fullmatch(line):
            return line

    return None


def load_omim_api_key(key_file: str = None) -> Optional[str]:
    """Load OMIM API key from file."""
    env_key = sanitize_omim_api_key(os.environ.get("OMIM_API_KEY"))
    if env_key:
        return env_key

    if key_file is None:
        # Default location
        project_root = Path(__file__).parent.parent.parent
        key_file = project_root / "API_KEYS" / "OMIM_API_KEY.txt"

    key_path = Path(key_file)
    if key_path.exists():
        with open(key_path) as f:
            return sanitize_omim_api_key(f.read())

    return None


class OMIMClient(BaseAPIClient):
    """Client for OMIM API."""

    api_name = "omim"
    base_url = "https://api.omim.org/api"

    def __init__(self, api_key: str = None, **kwargs):
        super().__init__(**kwargs)
        self.api_key = sanitize_omim_api_key(api_key) or load_omim_api_key()
        if not self.api_key:
            raise APIError("Valid plain-text OMIM API key required. Set OMIM_API_KEY in the environment.")

    def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Any:
        """Make HTTP request to OMIM API."""
        url = f"{self.base_url}/{endpoint}"

        params["apiKey"] = self.api_key
        params["format"] = "json"

        response = requests.get(url, params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def search_gene(self, gene_symbol: str) -> List[Dict[str, Any]]:
        """
        Search OMIM for a gene.

        Returns:
            List of matching OMIM entries
        """
        params = {
            "search": f"gene_symbol:{gene_symbol}",
            "include": "geneMap",
            "limit": 10
        }

        try:
            result = self.query("entry/search", params)
            entries = result.get("omim", {}).get("searchResponse", {}).get("entryList", [])
            return [e.get("entry", {}) for e in entries]
        except Exception:
            return []

    def get_gene_diseases(self, gene_symbol: str) -> List[Dict[str, Any]]:
        """
        Get diseases associated with a gene.

        Returns:
            List of disease associations with inheritance patterns
        """
        entries = self.search_gene(gene_symbol)

        diseases = []
        for entry in entries:
            gene_map = entry.get("geneMap", {})
            phenotypes = gene_map.get("phenotypeMapList", [])

            for pheno in phenotypes:
                pheno_map = pheno.get("phenotypeMap", {})
                diseases.append({
                    "mim_number": pheno_map.get("mimNumber"),
                    "phenotype": pheno_map.get("phenotype"),
                    "inheritance": pheno_map.get("phenotypeInheritance"),
                    "mapping_key": pheno_map.get("phenotypeMappingKey")
                })

        return diseases

    def get_inheritance_pattern(self, gene_symbol: str) -> List[str]:
        """
        Get inheritance patterns for diseases associated with a gene.

        Returns:
            List of inheritance patterns (e.g., ["AD", "AR"])
        """
        diseases = self.get_gene_diseases(gene_symbol)

        patterns = set()
        for disease in diseases:
            inheritance = disease.get("inheritance", "")
            if inheritance:
                # Parse inheritance string
                if "Autosomal dominant" in inheritance:
                    patterns.add("AD")
                if "Autosomal recessive" in inheritance:
                    patterns.add("AR")
                if "X-linked" in inheritance:
                    patterns.add("XL")
                if "Mitochondrial" in inheritance:
                    patterns.add("MT")

        return list(patterns)

    def is_disease_gene(self, gene_symbol: str) -> bool:
        """Check if gene has any disease associations in OMIM."""
        diseases = self.get_gene_diseases(gene_symbol)
        return len(diseases) > 0
