import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import ValidationError, validate


REPO_ROOT = Path(__file__).resolve().parents[1]
ANALYSIS_SCRIPTS = REPO_ROOT / "literature-analysis" / "scripts"
STAGE_RUNTIME_MODULE = "analysis_runtime.deterministic_core"
RUNTIME_DB_PATH = ANALYSIS_SCRIPTS / "analysis_runtime" / "runtime_db.py"
OUTPUT_SCHEMA_PATH = REPO_ROOT / "literature-analysis" / "assets" / "output.schema.json"


def load_runtime_db_module():
    spec = importlib.util.spec_from_file_location("literature_digest_runtime_db", RUNTIME_DB_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def canonical_mention(
    mention_id: str = "m00001",
    *,
    marker: str = "[1]",
    style: str = "numeric",
    reason: str | None = None,
    unresolved: bool = False,
) -> dict:
    mention = {
        "mention_id": mention_id,
        "marker": marker,
        "style": style,
        "line_start": 2,
        "line_end": 2,
        "snippet": "x [1]",
        "ref_number_hint": 1 if style == "numeric" else None,
        "year_hint": None,
        "surname_hint": None,
        "citation_label_hint": None,
        "citekey_hint": None,
    }
    if unresolved:
        mention["reason"] = reason
    return mention


def canonical_reference(source_id: str = "reference-1") -> dict:
    return {
        "sourceReferenceId": source_id,
        "extraction": {"raw": "[1] Smith, 2020.", "confidence": 0.8},
        "bibliography": {"title": "A", "authors": ["Smith"], "year": 2020},
        "matching": {},
    }


def canonical_references(*source_ids: str) -> dict:
    return {
        "schema": "source_reference_artifact.v1",
        "references": [canonical_reference(source_id) for source_id in (source_ids or ("reference-1",))],
    }


def canonical_citation_item(reference_id: str = "reference-1", *, mentions: list[dict] | None = None) -> dict:
    return {
        "sourceReferenceId": reference_id,
        "function": "background",
        "role_in_context": None,
        "topic": "topic",
        "usage": None,
        "keywords": [],
        "summary": "summary",
        "key_reference_reason": None,
        "confidence": 0.9,
        "mentions": [canonical_mention()] if mentions is None else mentions,
    }


def canonical_citation(
    *,
    items: list[dict] | None = None,
    unresolved: list[dict] | None = None,
    timeline: dict | None = None,
) -> dict:
    return {
        "schema": "citation_analysis_artifact.v1",
        "meta": {
            "language": "zh-CN",
            "scope": {"section_title": "Introduction", "line_start": 1, "line_end": 5},
            "scope_source": None,
            "scope_decision": {
                "selection_reason": None,
                "covered_sections": [],
                "fallback_from": None,
                "fallback_reason": None,
            },
            "mapping_reliability": "normal",
            "reference_extraction": {"status": "completed"},
        },
        "summary": "global citation summary",
        "timeline": timeline
        if timeline is not None
        else {name: {"summary": "", "sourceReferenceIds": []} for name in ("early", "mid", "recent")},
        "items": [canonical_citation_item()] if items is None else items,
        "unresolved": [] if unresolved is None else unresolved,
    }


class ValidateOutputTests(unittest.TestCase):
    def run_validate(
        self,
        mode: str,
        payload: dict,
        *,
        source_path: Path | None = None,
        preprocess_artifact: Path | None = None,
        db_path: Path | None = None,
        out_dir: Path | None = None,
    ) -> subprocess.CompletedProcess:
        args = [sys.executable, "-m", STAGE_RUNTIME_MODULE, "render_and_validate", "--mode", mode]
        if source_path is not None:
            args += ["--source-path", str(source_path)]
        if preprocess_artifact is not None:
            args += ["--preprocess-artifact", str(preprocess_artifact)]
        if db_path is not None:
            args += ["--db-path", str(db_path)]
        if out_dir is not None:
            args += ["--out-dir", str(out_dir)]
        return subprocess.run(
            args,
            input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env={**os.environ, "PYTHONPATH": str(ANALYSIS_SCRIPTS), "PYTHONDONTWRITEBYTECODE": "1"},
            check=False,
        )

    def _public_payload(self, representative_image: dict | None = None) -> dict:
        payload = {
            "digest_path": "/tmp/digest.md",
            "references_path": "/tmp/references.json",
            "citation_analysis_path": "/tmp/citation_analysis.json",
            "literature_matching_metadata_path": "/tmp/literature_matching_metadata.json",
                "literature_score_path": "",
            "provenance": {"generated_at": "2026-01-17T12:34:56Z", "input_hash": "sha256:abc", "model": "x"},
            "warnings": [],
            "error": {},
        }
        if representative_image is not None:
            payload["representative_image"] = representative_image
        return payload

    def test_output_schema_matches_representative_image_source_kind_rules(self):
        schema = json.loads(OUTPUT_SCHEMA_PATH.read_text(encoding="utf-8"))
        base_selected = {
            "status": "selected",
            "label": "Figure 1",
            "caption_quote": "Overview of the method.",
            "selection_reason": "This figure summarizes the pipeline.",
            "confidence": "medium",
        }

        validate(
            self._public_payload(
                {
                    **base_selected,
                    "source_kind": "markdown_image_ref",
                    "markdown_src_hint": "figures/overview.png",
                }
            ),
            schema,
        )
        with self.assertRaises(ValidationError):
            validate(self._public_payload({**base_selected, "source_kind": "markdown_image_ref"}), schema)
        with self.assertRaises(ValidationError):
            validate(
                self._public_payload(
                    {
                        **base_selected,
                        "source_kind": "pdf_figure_caption",
                        "markdown_src_hint": "figures/overview.png",
                    }
                ),
                schema,
            )
        validate(self._public_payload({**base_selected, "source_kind": "pdf_figure_caption", "page_hint": 4}), schema)

    def test_fix_rejects_noncanonical_artifacts_before_writing(self):
        cases = {
            "bare_references_array": (
                {"references": [{"raw": "[1] Smith", "DOI": "10.1234/x"}]},
                "invalid_reference_artifact",
            ),
            "reference_without_identity": (
                {
                    "references": {
                        "schema": "source_reference_artifact.v1",
                        "references": [
                            {
                                "extraction": {"raw": "[1] Smith", "confidence": 0.8},
                                "bibliography": {"title": "A", "authors": ["Smith"], "year": 2020},
                                "matching": {},
                            }
                        ],
                    }
                },
                "invalid_reference_artifact",
            ),
            "references_null": ({"references": None}, "invalid_reference_artifact"),
            "wrapped_matching_metadata": (
                {
                    "references": canonical_references(),
                    "citation_analysis": canonical_citation(),
                    "literature_matching_metadata": {
                        "literature_matching_metadata": {
                            "schema": "literature_matching_metadata.v1",
                            "key_terms": [],
                            "methods": [],
                            "problems": [],
                            "datasets": [],
                            "exclude_terms": [],
                        }
                    },
                },
                "citation_report_failed",
            ),
            "legacy_citation_shape": (
                {
                    "citation_analysis": {
                        "meta": {
                            "language": "zh-CN",
                            "scope": {"section_title": "Introduction", "line_start": 1, "line_end": 2},
                        },
                        "summary": "",
                        "items": [],
                        "unmapped_mentions": [],
                        "report_md": "",
                    }
                },
                "invalid_citation_artifact",
            ),
        }
        for label, (candidate, expected_code) in cases.items():
            with self.subTest(case=label), tempfile.TemporaryDirectory() as td:
                out_dir = Path(td) / "artifacts"
                out_dir.mkdir()
                existing_references = out_dir / "references.json"
                existing_citation = out_dir / "citation_analysis.json"
                existing_references.write_text("keep references", encoding="utf-8")
                existing_citation.write_text("keep citation", encoding="utf-8")

                p = self.run_validate("fix", candidate, out_dir=out_dir)
                self.assertEqual(p.returncode, 2, p.stdout.decode("utf-8", errors="replace"))
                payload = json.loads(p.stdout.decode("utf-8"))
                self.assertEqual(payload["error"]["code"], expected_code)
                self.assertEqual(existing_references.read_text(encoding="utf-8"), "keep references")
                self.assertEqual(existing_citation.read_text(encoding="utf-8"), "keep citation")
                self.assertEqual(
                    sorted(path.name for path in out_dir.iterdir()),
                    ["citation_analysis.json", "references.json"],
                )

    def test_fix_preserves_valid_canonical_artifacts(self):
        references = canonical_references("reference-1")
        citation = canonical_citation()
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "artifacts"
            p = self.run_validate(
                "fix",
                {
                    "references": references,
                    "citation_analysis": citation,
                    "digest": {"md": "## TL;DR\nbody\n"},
                    "error": {},
                },
                out_dir=out_dir,
            )
            self.assertEqual(p.returncode, 0, p.stdout.decode("utf-8", errors="replace"))
            fixed = json.loads(p.stdout.decode("utf-8"))
            self.assertEqual(fixed["error"], {})
            self.assertEqual(json.loads(Path(fixed["references_path"]).read_text(encoding="utf-8")), references)
            self.assertEqual(json.loads(Path(fixed["citation_analysis_path"]).read_text(encoding="utf-8")), citation)
            self.assertEqual(fixed["literature_score_path"], "")

    def test_check_reports_invalid(self):
        bad = {"digest_path": "", "references_path": "", "citation_analysis_path": ""}
        p = self.run_validate("check", bad)
        self.assertEqual(p.returncode, 2)
        report = json.loads(p.stdout.decode("utf-8"))
        self.assertFalse(report["ok"])
        self.assertTrue(any("missing required key" in e for e in report["errors"]))

    def test_check_rejects_invalid_citation_analysis_file(self):
        with tempfile.TemporaryDirectory() as td:
            ca_path = Path(td) / "citation_analysis.json"
            ca_path.write_text(json.dumps({"meta": {}}, ensure_ascii=False), encoding="utf-8")
            payload = {
                "digest_path": "",
                "references_path": "",
                "citation_analysis_path": str(ca_path),
                "literature_matching_metadata_path": "",
                "literature_score_path": "",
                "provenance": {"generated_at": "2026-01-17T12:34:56Z", "input_hash": "sha256:abc", "model": "x"},
                "warnings": [],
                "error": {},
            }
            p = self.run_validate("check", payload)
            self.assertEqual(p.returncode, 2)
            report = json.loads(p.stdout.decode("utf-8"))
            self.assertFalse(report["ok"])
            self.assertTrue(any("citation_analysis" in e for e in report["errors"]))

    def test_check_rejects_invalid_literature_matching_metadata_file(self):
        with tempfile.TemporaryDirectory() as td:
            metadata_path = Path(td) / "literature_matching_metadata.json"
            payload = {
                "digest_path": "",
                "references_path": "",
                "citation_analysis_path": "",
                "literature_matching_metadata_path": str(metadata_path),
                "literature_score_path": "",
                "provenance": {"generated_at": "2026-01-17T12:34:56Z", "input_hash": "sha256:abc", "model": "x"},
                "warnings": [],
                "error": {},
            }
            valid = {
                "schema": "literature_matching_metadata.v1",
                "key_terms": [], "methods": [], "problems": [], "datasets": [], "exclude_terms": [],
            }
            metadata_path.write_text(json.dumps(valid), encoding="utf-8")
            accepted = self.run_validate("check", payload)
            self.assertEqual(accepted.returncode, 0, accepted.stdout.decode("utf-8"))
            self.assertTrue(json.loads(accepted.stdout)["ok"])
            metadata_path.write_text(json.dumps({**valid, "schema": "v0"}), encoding="utf-8")
            p = self.run_validate("check", payload)
            self.assertEqual(p.returncode, 2)
            report = json.loads(p.stdout.decode("utf-8"))
            self.assertFalse(report["ok"])

    def test_check_rejects_duplicate_mention_ids(self):
        with tempfile.TemporaryDirectory() as td:
            ca_path = Path(td) / "citation_analysis.json"
            ca_obj = canonical_citation(
                items=[canonical_citation_item(mentions=[canonical_mention("m00001")])],
                unresolved=[
                    canonical_mention(
                        "m00001",
                        marker="(Smith, 2020)",
                        style="author-year",
                        reason="ambiguous",
                        unresolved=True,
                    )
                ],
            )
            ca_path.write_text(json.dumps(ca_obj, ensure_ascii=False), encoding="utf-8")
            payload = {
                "digest_path": "",
                "references_path": "",
                "citation_analysis_path": str(ca_path),
                "literature_matching_metadata_path": "",
                "literature_score_path": "",
                "provenance": {"generated_at": "2026-01-17T12:34:56Z", "input_hash": "sha256:abc", "model": "x"},
                "warnings": [],
                "error": {},
            }
            p = self.run_validate("check", payload)
            self.assertEqual(p.returncode, 2)
            report = json.loads(p.stdout.decode("utf-8"))
            self.assertTrue(any("mention_id must be unique" in e for e in report["errors"]))

    def test_check_rejects_mention_coverage_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            ca_path = Path(td) / "citation_analysis.json"
            preprocess_path = Path(td) / "citation_mentions_export.json"
            ca_obj = canonical_citation(
                items=[canonical_citation_item(mentions=[canonical_mention("m00001")])],
                unresolved=[],
            )
            preprocess_obj = {"stats": {"total_mentions": 2}}
            ca_path.write_text(json.dumps(ca_obj, ensure_ascii=False), encoding="utf-8")
            preprocess_path.write_text(json.dumps(preprocess_obj, ensure_ascii=False), encoding="utf-8")
            payload = {
                "digest_path": "",
                "references_path": "",
                "citation_analysis_path": str(ca_path),
                "literature_matching_metadata_path": "",
                "literature_score_path": "",
                "provenance": {"generated_at": "2026-01-17T12:34:56Z", "input_hash": "sha256:abc", "model": "x"},
                "warnings": [],
                "error": {},
            }
            p = self.run_validate("check", payload, preprocess_artifact=preprocess_path)
            self.assertEqual(p.returncode, 2)
            report = json.loads(p.stdout.decode("utf-8"))
            self.assertTrue(any("mention coverage mismatch" in e for e in report["errors"]))

    def test_check_rejects_citation_reference_link_mismatch(self):
        cases = {
            "item": (
                canonical_references("reference-1"),
                canonical_citation(items=[canonical_citation_item("missing-reference")], unresolved=[]),
                "sourceReferenceId",
            ),
            "timeline": (
                canonical_references("reference-1"),
                canonical_citation(
                    items=[canonical_citation_item("reference-1", mentions=[])],
                    unresolved=[],
                    timeline={
                        "early": {"summary": "", "sourceReferenceIds": ["missing-reference"]},
                        "mid": {"summary": "", "sourceReferenceIds": []},
                        "recent": {"summary": "", "sourceReferenceIds": []},
                    },
                ),
                "timeline",
            ),
        }
        for label, (references, citation, expected_message) in cases.items():
            with self.subTest(case=label), tempfile.TemporaryDirectory() as td:
                references_path = Path(td) / "references.json"
                citation_path = Path(td) / "citation_analysis.json"
                references_path.write_text(json.dumps(references, ensure_ascii=False), encoding="utf-8")
                citation_path.write_text(json.dumps(citation, ensure_ascii=False), encoding="utf-8")
                payload = {
                    "digest_path": "",
                    "references_path": str(references_path),
                    "citation_analysis_path": str(citation_path),
                    "literature_matching_metadata_path": "",
                    "literature_score_path": "",
                    "provenance": {"generated_at": "2026-01-17T12:34:56Z", "input_hash": "sha256:abc", "model": "x"},
                    "warnings": [],
                    "error": {},
                }
                p = self.run_validate("check", payload)
                self.assertEqual(p.returncode, 2, p.stdout.decode("utf-8", errors="replace"))
                report = json.loads(p.stdout.decode("utf-8"))
                self.assertFalse(report["ok"])
                self.assertTrue(
                    any(expected_message in error for error in report["errors"]),
                    report["errors"],
                )

    def test_check_accepts_stage_error_code_shape(self):
        payload = {
            "digest_path": "",
            "references_path": "",
            "citation_analysis_path": "",
            "literature_matching_metadata_path": "",
                "literature_score_path": "",
            "provenance": {"generated_at": "2026-01-17T12:34:56Z", "input_hash": "sha256:abc", "model": "x"},
            "warnings": [],
            "error": {"code": "citation_merge_failed", "message": "coverage mismatch"},
        }
        p = self.run_validate("check", payload)
        self.assertEqual(p.returncode, 0, p.stdout.decode("utf-8"))

    def test_render_mode_rejects_explicit_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            source_path = Path(td) / "paper.md"
            source_path.write_text("# Title\n", encoding="utf-8")
            p = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    STAGE_RUNTIME_MODULE,
                    "render_and_validate",
                    "--mode",
                    "render",
                    "--source-path",
                    str(source_path),
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={**os.environ, "PYTHONPATH": str(ANALYSIS_SCRIPTS), "PYTHONDONTWRITEBYTECODE": "1"},
                check=False,
            )
            self.assertEqual(p.returncode, 2)
            payload = json.loads(p.stdout.decode("utf-8"))
            self.assertEqual(payload["error"]["code"], "citation_report_failed")

    def test_fix_mode_still_accepts_out_dir(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "artifacts"
            payload = {
                "digest": {"md": "## TL;DR\n..."},
                "references": canonical_references(),
                "citation_analysis": canonical_citation(),
                "provenance": {"generated_at": "2026-01-17T12:34:56Z", "input_hash": "sha256:abc", "model": "x"},
                "warnings": [],
                "error": {},
            }
            p = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    STAGE_RUNTIME_MODULE,
                    "render_and_validate",
                    "--mode",
                    "fix",
                    "--out-dir",
                    str(out_dir),
                ],
                input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={**os.environ, "PYTHONPATH": str(ANALYSIS_SCRIPTS), "PYTHONDONTWRITEBYTECODE": "1"},
                check=False,
            )
            self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", errors="replace"))
            fixed = json.loads(p.stdout.decode("utf-8"))
            self.assertEqual(Path(fixed["digest_path"]), out_dir / "digest.md")
            self.assertEqual(Path(fixed["references_path"]), out_dir / "references.json")
            self.assertEqual(Path(fixed["citation_analysis_path"]), out_dir / "citation_analysis.json")
            self.assertEqual(Path(fixed["literature_matching_metadata_path"]), out_dir / "literature_matching_metadata.json")
            self.assertEqual(
                json.loads(Path(fixed["references_path"]).read_text(encoding="utf-8")),
                payload["references"],
            )
            self.assertEqual(
                json.loads(Path(fixed["citation_analysis_path"]).read_text(encoding="utf-8")),
                payload["citation_analysis"],
            )

    def test_check_rejects_db_registry_mismatch(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            digest_path = Path(td) / "digest.md"
            references_path = Path(td) / "references.json"
            citation_path = Path(td) / "citation_analysis.json"
            matching_path = Path(td) / "literature_matching_metadata.json"
            digest_path.write_text("x\n", encoding="utf-8")
            references_path.write_text(
                json.dumps({"schema": "source_reference_artifact.v1", "references": []}, ensure_ascii=False),
                encoding="utf-8",
            )
            citation_path.write_text(
                json.dumps(canonical_citation(items=[], unresolved=[]), ensure_ascii=False),
                encoding="utf-8",
            )
            matching_path.write_text(
                json.dumps(
                    {
                        "schema": "literature_matching_metadata.v1",
                        "key_terms": [],
                        "methods": [],
                        "problems": [],
                        "datasets": [],
                        "exclude_terms": [],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.set_runtime_input(connection, "generated_at", "2026-01-17T12:34:56Z")
                runtime_db.set_runtime_input(connection, "input_hash", "sha256:abc")
                runtime_db.set_runtime_input(connection, "model", "x")
                runtime_db.register_artifact(
                    connection,
                    artifact_key="digest_path",
                    path=Path(td) / "other_digest.md",
                    is_required=True,
                    media_type="text/markdown",
                    source_table="digest_slots",
                )
                runtime_db.register_artifact(
                    connection,
                    artifact_key="references_path",
                    path=references_path,
                    is_required=True,
                    media_type="application/json",
                    source_table="reference_items",
                )
                runtime_db.register_artifact(
                    connection,
                    artifact_key="citation_analysis_path",
                    path=citation_path,
                    is_required=True,
                    media_type="application/json",
                    source_table="citation_summary",
                )
                runtime_db.register_artifact(
                    connection,
                    artifact_key="literature_matching_metadata_path",
                    path=matching_path,
                    is_required=True,
                    media_type="application/json",
                    source_table="literature_matching_metadata",
                )
                connection.commit()
            payload = {
                "digest_path": str(digest_path),
                "references_path": str(references_path),
                "citation_analysis_path": str(citation_path),
                "literature_matching_metadata_path": str(matching_path),
                "literature_score_path": "",
                "provenance": {"generated_at": "2026-01-17T12:34:56Z", "input_hash": "sha256:abc", "model": "x"},
                "warnings": [],
                "error": {},
            }
            p = self.run_validate("check", payload, db_path=db_path)
            self.assertEqual(p.returncode, 2)
            report = json.loads(p.stdout.decode("utf-8"))
            self.assertTrue(any("artifact registry" in e for e in report["errors"]))


if __name__ == "__main__":
    unittest.main()
