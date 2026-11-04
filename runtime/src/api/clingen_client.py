"""
ClinGen reference data client.

Loads and queries ClinGen Dosage Sensitivity and Gene-Disease Validity
datasets from local CSV downloads. No API key required — uses bulk
downloads from https://search.clinicalgenome.org/kb/downloads

Data files expected in Data/ClinGen_references/ directory:
  - ClinGen_dosage_sensitivity_genes.csv
  - ClinGen_gene_disease_validity.csv
"""

import csv
import io
from pathlib import Path
from typing import Any, Dict, List, Optional


class ClinGenClient:
    """Client for ClinGen reference data lookups."""

    DOSAGE_FILE = "ClinGen_dosage_sensitivity_genes.csv"
    VALIDITY_FILE = "ClinGen_gene_disease_validity.csv"

    # Known header markers for finding the real header row
    DOSAGE_HEADER_MARKER = "GENE SYMBOL"
    VALIDITY_HEADER_MARKER = "GENE SYMBOL"

    def __init__(self, data_dir: Optional[str] = None):
        if data_dir:
            self.data_dir = Path(data_dir)
        else:
            # Default: ClinGen_references/ relative to project root
            self.data_dir = Path(__file__).parent.parent.parent / "Data" / "ClinGen_references"

        self._dosage: Optional[Dict[str, Dict]] = None
        self._validity: Optional[Dict[str, List[Dict]]] = None

    # ── Data Loading ────────────────────────────────────────────────

    def _find_header_row(self, lines: List[str], marker: str) -> int:
        """Find the header row index by looking for a known column name."""
        for i, line in enumerate(lines):
            if marker in line.upper():
                return i
        raise ValueError(f"Header row with '{marker}' not found in CSV")

    def _parse_csv(self, filepath: Path, header_marker: str) -> tuple:
        """Parse a ClinGen CSV, skipping metadata rows and separators.

        Returns (header_list, data_rows) where data_rows is a list of
        lists, excluding separator rows (those starting with '+++').
        """
        text = filepath.read_text(encoding="utf-8")
        lines = text.strip().split("\n")

        header_idx = self._find_header_row(lines, header_marker)

        # Parse from header row onward
        reader = csv.reader(io.StringIO("\n".join(lines[header_idx:])))
        header = next(reader)
        header = [h.strip() for h in header]

        data_rows = []
        for row in reader:
            # Skip separator rows (++++++++)
            if row and row[0].strip().startswith("+++"):
                continue
            # Skip empty rows
            if not row or all(cell.strip() == "" for cell in row):
                continue
            data_rows.append([cell.strip() for cell in row])

        return header, data_rows

    def load_dosage(self) -> Dict[str, Dict]:
        """Load dosage sensitivity data. Returns dict keyed by gene symbol."""
        if self._dosage is not None:
            return self._dosage

        filepath = self.data_dir / self.DOSAGE_FILE
        if not filepath.exists():
            raise FileNotFoundError(f"Dosage sensitivity file not found: {filepath}")

        header, rows = self._parse_csv(filepath, self.DOSAGE_HEADER_MARKER)

        # Expected columns: GENE SYMBOL, HGNC ID, HAPLOINSUFFICIENCY,
        #                    TRIPLOSENSITIVITY, ONLINE REPORT, DATE
        self._dosage = {}
        for row in rows:
            if len(row) >= 4:
                gene = row[0].upper()
                self._dosage[gene] = {
                    "gene_symbol": row[0],
                    "hgnc_id": row[1] if len(row) > 1 else "",
                    "haploinsufficiency": row[2] if len(row) > 2 else "",
                    "triplosensitivity": row[3] if len(row) > 3 else "",
                }

        return self._dosage

    def load_validity(self) -> Dict[str, List[Dict]]:
        """Load gene-disease validity data. Returns dict keyed by gene symbol."""
        if self._validity is not None:
            return self._validity

        filepath = self.data_dir / self.VALIDITY_FILE
        if not filepath.exists():
            raise FileNotFoundError(f"Gene-disease validity file not found: {filepath}")

        header, rows = self._parse_csv(filepath, self.VALIDITY_HEADER_MARKER)

        # Expected columns: GENE SYMBOL, GENE ID (HGNC), DISEASE LABEL,
        #   DISEASE ID (MONDO), MOI, SOP, CLASSIFICATION, ONLINE REPORT,
        #   CLASSIFICATION DATE, GCEP
        self._validity = {}
        for row in rows:
            if len(row) >= 7:
                gene = row[0].upper()
                entry = {
                    "gene_symbol": row[0],
                    "hgnc_id": row[1] if len(row) > 1 else "",
                    "disease": row[2] if len(row) > 2 else "",
                    "disease_id": row[3] if len(row) > 3 else "",
                    "moi": row[4] if len(row) > 4 else "",
                    "classification": row[6] if len(row) > 6 else "",
                }
                if gene not in self._validity:
                    self._validity[gene] = []
                self._validity[gene].append(entry)

        return self._validity

    # ── Lookups ─────────────────────────────────────────────────────

    def get_dosage(self, gene_symbol: str) -> Dict[str, Any]:
        """Look up dosage sensitivity for a single gene.

        Returns dict with haploinsufficiency, triplosensitivity, and curated flag.
        Returns curated=False with null values if gene not in ClinGen.
        """
        dosage = self.load_dosage()
        entry = dosage.get(gene_symbol.upper())
        if entry:
            return {**entry, "curated": True}
        return {
            "gene_symbol": gene_symbol,
            "hgnc_id": None,
            "haploinsufficiency": None,
            "triplosensitivity": None,
            "curated": False,
        }

    def get_validity(self, gene_symbol: str) -> Dict[str, Any]:
        """Look up gene-disease validity curations for a single gene.

        Returns dict with list of curations sorted by classification strength.
        Returns curated=False with empty list if gene not in ClinGen.
        """
        CLASSIFICATION_ORDER = {
            "Definitive": 0,
            "Strong": 1,
            "Moderate": 2,
            "Limited": 3,
            "Disputed": 4,
            "Refuted": 5,
            "No Known Disease Relationship": 6,
        }

        validity = self.load_validity()
        entries = validity.get(gene_symbol.upper(), [])
        if entries:
            sorted_entries = sorted(
                entries,
                key=lambda e: CLASSIFICATION_ORDER.get(e["classification"], 99)
            )
            return {"curations": sorted_entries, "curated": True}
        return {"curations": [], "curated": False}

    def get_gene(self, gene_symbol: str) -> Dict[str, Any]:
        """Combined lookup: dosage + validity for a single gene.

        Returns structured result with dosage, validity, and human-readable summary.
        """
        dosage = self.get_dosage(gene_symbol)
        validity = self.get_validity(gene_symbol)

        # Build one-liner summary
        parts = []
        if dosage["curated"]:
            hi = dosage["haploinsufficiency"]
            if "Sufficient" in hi:
                parts.append("Haploinsufficient (Sufficient Evidence)")
            elif "Emerging" in hi:
                parts.append("Haploinsufficient (Emerging Evidence)")
            elif "Little" in hi:
                parts.append("Little Evidence for Haploinsufficiency")
            elif "Recessive" in hi:
                parts.append("Autosomal Recessive gene (not HI)")
            elif "Dosage Sensitivity Unlikely" in hi:
                parts.append("Dosage Sensitivity Unlikely")
            else:
                parts.append(f"HI: {hi}")

        if validity["curated"]:
            for entry in validity["curations"]:
                if entry["classification"] in ("Definitive", "Strong"):
                    parts.append(
                        f"{entry['disease']} ({entry['classification']}, {entry['moi']})"
                    )

        summary = "; ".join(parts) if parts else "Not curated in ClinGen"

        return {
            "gene": gene_symbol,
            "hgnc_id": dosage.get("hgnc_id") or (
                validity["curations"][0]["hgnc_id"] if validity["curations"] else None
            ),
            "dosage": dosage,
            "validity": validity,
            "summary": summary,
        }

    def get_batch(self, gene_symbols: List[str]) -> Dict[str, Dict]:
        """Batch lookup for multiple genes.

        Deduplicates, preserves input order, handles empty/whitespace entries.
        """
        seen = set()
        unique_genes = []
        for g in gene_symbols:
            g = g.strip()
            if g and g.upper() not in seen:
                seen.add(g.upper())
                unique_genes.append(g)

        results = {}
        for gene in unique_genes:
            results[gene] = self.get_gene(gene)

        return results

    def get_stats(self) -> Dict[str, Any]:
        """Return dataset summary statistics."""
        dosage = self.load_dosage()
        validity = self.load_validity()

        # Count classification distribution
        classif_counts = {}
        for entries in validity.values():
            for entry in entries:
                c = entry["classification"]
                classif_counts[c] = classif_counts.get(c, 0) + 1

        # Count dosage categories
        dosage_counts = {}
        for entry in dosage.values():
            hi = entry["haploinsufficiency"]
            dosage_counts[hi] = dosage_counts.get(hi, 0) + 1

        return {
            "dosage_genes": len(dosage),
            "validity_genes": len(validity),
            "validity_curations": sum(len(v) for v in validity.values()),
            "classification_distribution": dict(
                sorted(classif_counts.items(), key=lambda x: -x[1])
            ),
            "dosage_distribution": dict(
                sorted(dosage_counts.items(), key=lambda x: -x[1])
            ),
        }
