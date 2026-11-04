"""Functional offline checks for released tools, case isolation, and scoring."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PublicPackageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="liteodyssey-test-")
        self.addCleanup(self.temporary.cleanup)
        self.scratch = Path(self.temporary.name)
        self.env = dict(os.environ)
        for key in ("OMIM_API_KEY", "OMIM_DOWNLOAD_KEY", "NCBI_API_KEY", "PUBMED_API_KEY", "PUB_MED_API_KEY", "GNOMAD_CONSTRAINT_FILE"):
            self.env.pop(key, None)
        self.env.update({
            "PYTHONDONTWRITEBYTECODE": "1",
            "LITEODYSSEY_CACHE_DIR": str(self.scratch / "cache"),
            "OMIM_DATA_DIR": str(self.scratch / "absent-reference-data"),
            "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", ""),
        })

    def command(self, relative, *args, success=True):
        command = (["bash"] if relative.endswith(".sh") else [sys.executable])
        result = subprocess.run(command + [str(ROOT / relative)] + list(args), env=self.env, text=True, capture_output=True, timeout=30)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result

    def write(self, name, data):
        destination = self.scratch / name
        destination.write_text(json.dumps(data), encoding="utf-8")
        return str(destination)

    def predictions(self, records, *extra, success=True):
        filename = self.write("predictions.json", records)
        return self.command(
            "benchmarks/score_predictions.py",
            "--inputs", str(ROOT / "examples/inputs/synthetic.json"),
            "--truth", str(ROOT / "examples/assessment/synthetic_truth.json"),
            "--predictions", filename, *extra, success=success,
        )

    def example_predictions(self):
        return json.loads((ROOT / "examples/synthetic_predictions.json").read_text())

    def test_five_command_help_interfaces(self):
        for name in ("dx-monarch", "dx-omim", "dx-clingen", "dx-gene-evidence", "dx-pubmed"):
            with self.subTest(tool=name):
                self.command("runtime/bin/" + name, "--help")

    def test_real_clingen_snapshot(self):
        record = json.loads(self.command("runtime/bin/dx-clingen", "gene", "--name", "MECP2").stdout)
        self.assertEqual(record["gene"], "MECP2")
        self.assertEqual(record["hgnc_id"], "HGNC:6990")
        self.assertTrue(record["dosage"]["curated"])
        self.assertTrue(any(item["disease_id"] == "MONDO:0010726" for item in record["validity"]["curations"]))

    def test_clingen_build_without_omim(self):
        self.command("runtime/build.sh", "--clingen-only")

    def test_omim_missing_data_is_visible(self):
        result = self.command("runtime/bin/dx-omim", "search", "--query", "seizure hypotonia", success=False)
        self.assertIn("requires acquired reference data", result.stderr)

    def test_constraint_uses_synthetic_local_table_without_credentials(self):
        table = self.scratch / "synthetic-constraint.tsv"
        table.write_text("gene\tlof.pLI\tlof.oe_ci.upper\tlof.oe\tmis.oe\nTESTGENE\t0.95\t0.2\t0.1\t0.7\n")
        self.env["GNOMAD_CONSTRAINT_FILE"] = str(table)
        result = json.loads(self.command("runtime/bin/dx-gene-evidence", "--genes", "TESTGENE", "--timeout", "3").stdout)
        self.assertEqual(result["TESTGENE"]["pli"], 0.95)
        self.assertEqual(result["TESTGENE"]["loeuf"], 0.2)
        self.assertIn("not set", result["TESTGENE"]["omim_note"])

    def test_reference_verification_rejects_missing_installation(self):
        self.command("runtime/build.sh", "--verify", "--data-dir", str(self.scratch / "absent"), success=False)

    def test_timeout_preserves_child_exit_status(self):
        result = self.command("runtime/scripts/run_with_timeout.py", "5", sys.executable, "-c", "raise SystemExit(7)", success=False)
        self.assertEqual(result.returncode, 7)

    def test_timeout_bounds_long_child(self):
        result = self.command("runtime/scripts/run_with_timeout.py", "1", sys.executable, "-c", "import time; time.sleep(30)", success=False)
        self.assertEqual(result.returncode, 124)

    def test_bundled_case_sets_have_exact_joins(self):
        result = json.loads(self.command("benchmarks/validate_cases.py").stdout)
        self.assertEqual(result["total"], 873)
        self.assertTrue(all(item["exact_join"] for item in result["datasets"]))

    def test_export_reads_input_only_and_refuses_overwrite(self):
        output = self.scratch / "diagnostic/inputs/case.json"
        args = ("--inputs", str(ROOT / "benchmarks/inputs/phenopacket_mapped_150.json"), "--case-id", "PM_001", "--output", str(output))
        self.command("benchmarks/prepare_case.py", *args)
        record = json.loads(output.read_text())
        self.assertEqual(record["case_id"], "PM_001")
        self.assertNotIn("disease_id", record)
        self.assertNotIn("patient_id", record)
        self.command("benchmarks/prepare_case.py", *args, success=False)

    def test_input_validation_rejects_answer_field(self):
        cases = json.loads((ROOT / "examples/inputs/synthetic.json").read_text())
        cases[0]["disease_id"] = "TEST:ALPHA"
        source = self.write("leaky-inputs.json", cases)
        result = self.command("benchmarks/prepare_case.py", "--inputs", source, "--case-id", "SYNTHETIC_001", "--output", str(self.scratch / "out.json"), success=False)
        self.assertIn("unexpected input fields", result.stderr)

    def test_known_synthetic_scores(self):
        result = json.loads(self.predictions(self.example_predictions()).stdout)
        self.assertEqual(result["denominator"], 2)
        self.assertEqual(result["recall_at_k"]["1"]["value"], 0.5)
        self.assertEqual(result["recall_at_k"]["5"]["value"], 1.0)
        self.assertEqual(set(result["sha256"]), {"inputs", "truth", "predictions"})

    def test_missing_prediction_is_an_error(self):
        result = self.predictions(self.example_predictions()[:1], success=False)
        self.assertIn("Missing predictions", result.stderr)

    def test_allowed_missing_stays_in_denominator(self):
        result = json.loads(self.predictions(self.example_predictions()[:1], "--allow-missing").stdout)
        self.assertEqual(result["denominator"], 2)
        self.assertEqual(result["missing_predictions"], 1)
        self.assertEqual(result["recall_at_k"]["5"]["value"], 0.5)

    def test_all_missing_can_be_counted_as_misses(self):
        result = json.loads(self.predictions([], "--allow-missing").stdout)
        self.assertEqual(result["missing_predictions"], 2)
        self.assertEqual(result["recall_at_k"]["1"]["value"], 0.0)

    def test_duplicate_case_id_is_rejected(self):
        records = self.example_predictions()
        result = self.predictions(records + records[:1], success=False)
        self.assertIn("Duplicate case_id", result.stderr)

    def test_unknown_case_is_rejected(self):
        records = self.example_predictions()
        records[0]["case_id"] = "OTHER"
        result = self.predictions(records, success=False)
        self.assertIn("Unexpected prediction", result.stderr)

    def test_duplicate_ranks_are_rejected_after_normalization(self):
        records = self.example_predictions()
        records[0]["ranked_diseases"] = ["MIM:123456", "OMIM:123456"]
        result = self.predictions(records, success=False)
        self.assertIn("duplicate ranked", result.stderr)

    def test_explicit_failed_case_is_a_miss(self):
        records = self.example_predictions()
        records[0] = {"case_id": "SYNTHETIC_001", "ranked_diseases": [], "error": "retrieval unavailable"}
        result = json.loads(self.predictions(records).stdout)
        self.assertEqual(result["error_predictions"], 1)
        self.assertEqual(result["recall_at_k"]["1"]["correct"], 0)

    def test_failure_cannot_also_contain_predictions(self):
        records = self.example_predictions()
        records[0]["error"] = "failed"
        result = self.predictions(records, success=False)
        self.assertIn("empty ranked_diseases", result.stderr)

    def test_primary_identifier_score_on_real_cases(self):
        truth = json.loads((ROOT / "benchmarks/assessment/truth/phenopacket_mapped_150.json").read_text())
        predictions = [{"case_id": row["case_id"], "ranked_diseases": [row["disease_id"]]} for row in truth]
        # This checks the scoring path with supplied answers; it is not a model run.
        result = self.command("benchmarks/score_predictions.py", "--inputs", str(ROOT / "benchmarks/inputs/phenopacket_mapped_150.json"), "--truth", str(ROOT / "benchmarks/assessment/truth/phenopacket_mapped_150.json"), "--predictions", self.write("known-answers.json", predictions))
        self.assertEqual(json.loads(result.stdout)["recall_at_k"]["1"]["correct"], 150)

    def test_release_integrity_and_tamper_detection(self):
        self.command("runtime/scripts/verify_release.py")
        copied = self.scratch / "package"
        shutil.copytree(ROOT, copied, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        with (copied / "README.md").open("a") as handle:
            handle.write("\nchanged\n")
        result = subprocess.run([sys.executable, str(copied / "runtime/scripts/verify_release.py")], env=self.env, capture_output=True, text=True, timeout=15)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Digest mismatch", result.stderr)


if __name__ == "__main__":
    unittest.main()
