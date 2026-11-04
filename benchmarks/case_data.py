"""Read input-only phenotype cases and separately supplied assessment records."""

import json
import re
from pathlib import Path

INPUT_FIELDS = {
    "case_id", "labeled_hpo", "excluded_labeled_hpo", "observed_hpo",
    "excluded_hpo", "n_observed", "n_excluded", "sex", "age",
}
HPO = re.compile(r"HP:\d{7}\Z")
IDENTIFIER = re.compile(r"[A-Z][A-Z0-9_-]*:[A-Za-z0-9._-]+\Z")


def read_records(filename, allow_empty=False):
    records = json.loads(Path(filename).read_text(encoding="utf-8"))
    if not isinstance(records, list) or (not records and not allow_empty):
        raise ValueError("Expected a nonempty JSON array of records")
    indexed = {}
    for row in records:
        if not isinstance(row, dict):
            raise ValueError("Each record must be an object")
        case_id = row.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id != case_id.strip():
            raise ValueError("Each record needs a nonempty, trimmed case_id")
        if case_id in indexed:
            raise ValueError(f"Duplicate case_id: {case_id}")
        indexed[case_id] = row
    return indexed


def read_inputs(filename):
    cases = read_records(filename)
    for case_id, row in cases.items():
        extra = set(row) - INPUT_FIELDS
        if extra:
            raise ValueError(f"{case_id}: unexpected input fields: {sorted(extra)}")
        if ("labeled_hpo" in row) == ("observed_hpo" in row):
            raise ValueError(f"{case_id}: supply one observed HPO representation")
        observed_key, excluded_key = (
            ("labeled_hpo", "excluded_labeled_hpo")
            if "labeled_hpo" in row else ("observed_hpo", "excluded_hpo")
        )
        unused_excluded = "excluded_hpo" if observed_key == "labeled_hpo" else "excluded_labeled_hpo"
        if unused_excluded in row:
            raise ValueError(f"{case_id}: mixed HPO representations")
        for key, count_key in ((observed_key, "n_observed"), (excluded_key, "n_excluded")):
            terms = row.get(key, [])
            if not isinstance(terms, list):
                raise ValueError(f"{case_id}: {key} must be an array")
            for term in terms:
                if not isinstance(term, dict) or not isinstance(term.get("id"), str):
                    raise ValueError(f"{case_id}: each HPO term needs an id")
                if not HPO.fullmatch(term["id"]) or set(term) - {"id", "name", "label"}:
                    raise ValueError(f"{case_id}: invalid HPO term")
                if any(not isinstance(term[key], str) for key in ("name", "label") if key in term):
                    raise ValueError(f"{case_id}: HPO labels must be strings")
            if count_key in row and (type(row[count_key]) is not int or row[count_key] != len(terms)):
                raise ValueError(f"{case_id}: {count_key} does not match its terms")
        if not row[observed_key]:
            raise ValueError(f"{case_id}: at least one observed HPO term is required")
    return cases


def normalize_identifier(value):
    if not isinstance(value, str):
        raise ValueError("Disease identifiers must be strings")
    value = value.strip()
    if re.fullmatch(r"\d{6}", value):
        value = "OMIM:" + value
    elif ":" in value:
        prefix, local = value.split(":", 1)
        prefix = "OMIM" if prefix.upper() == "MIM" else prefix.upper()
        value = prefix + ":" + local
    if not IDENTIFIER.fullmatch(value):
        raise ValueError(f"Expected a namespace-qualified disease identifier: {value!r}")
    if value.startswith("OMIM:") and not re.fullmatch(r"OMIM:\d{6}", value):
        raise ValueError(f"OMIM identifiers need six digits: {value!r}")
    return value


def read_truth(filename):
    truth = read_records(filename)
    for case_id, row in truth.items():
        row["disease_id"] = normalize_identifier(row.get("disease_id"))
    return truth


def require_same_cases(inputs, truth):
    if inputs.keys() != truth.keys():
        raise ValueError(
            f"Input/truth mismatch: {len(inputs.keys() - truth.keys())} without truth, "
            f"{len(truth.keys() - inputs.keys())} without inputs"
        )
