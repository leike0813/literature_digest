import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema import ValidationError, validate


REPO_ROOT = Path(__file__).resolve().parents[1]
ANALYSIS_SCRIPTS = REPO_ROOT / "literature-analysis" / "scripts"
RENDER_SCHEMAS = REPO_ROOT / "literature-analysis" / "assets" / "render_schemas"
RUN_ANALYSIS = REPO_ROOT / "literature-analysis" / "scripts" / "run_analysis.py"
sys.dont_write_bytecode = True


def load_runtime_modules():
    scripts_path = str(ANALYSIS_SCRIPTS)
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    from analysis_runtime import profiles, runtime_db  # noqa: PLC0415

    return profiles, runtime_db


def literature_classification() -> dict:
    return {
        "disciplines": ["computer science"],
        "profile_id": "quantitative_empirical",
        "confidence": "high",
        "reason": "Fixture uses quantitative evaluation.",
    }


def citation_mentions() -> list[dict]:
    return [
        {
            "mention_id": "m00001",
            "marker": "[1]",
            "style": "numeric",
            "line_start": 2,
            "line_end": 2,
            "snippet": "snippet",
        }
    ]


class RenderFinalArtifactsTests(unittest.TestCase):
    def _prepare_finalizable_db(self, root: Path, *, mentions: list[dict] | None = None) -> Path:
        profiles, runtime_db = load_runtime_modules()
        source_path = root / "paper.md"
        normalized_source = "# Title\n"
        source_path.write_text(normalized_source, encoding="utf-8")
        db_path = root / ".literature_analysis_tmp" / "literature_analysis.db"
        runtime_db.initialize_database(db_path)

        with runtime_db.connect_db(db_path) as connection:
            runtime_db.set_runtime_input(connection, "source_path", str(source_path))
            runtime_db.set_runtime_input(connection, "working_dir", str(root))
            runtime_db.set_runtime_input(connection, "tmp_dir", str(db_path.parent))
            runtime_db.set_runtime_input(connection, "db_path", str(db_path))
            runtime_db.set_runtime_input(connection, "result_json_path", str(root / "literature-analysis.result.json"))
            runtime_db.set_runtime_input(connection, "output_dir", str(root))
            runtime_db.set_runtime_input(connection, "generated_at", "2026-03-23T00:00:00Z")
            runtime_db.set_runtime_input(connection, "input_hash", "sha256:abc")
            runtime_db.set_runtime_input(connection, "model", "x")
            runtime_db.set_runtime_input(connection, "language", "zh-CN")
            runtime_db.store_source_document(
                connection,
                doc_key="normalized_source",
                content=normalized_source,
                metadata={},
            )
            connection.commit()
            classification = literature_classification()
            classified, code = profiles.persist_classification(
                db_path,
                {"literature_classification": classification},
            )
            self.assertEqual(code, 0, classified)
            _profile, rubric = profiles.resolve_profile(
                profiles.load_catalogue(), classification["profile_id"]
            )
            runtime_db.store_digest_slots(
                connection,
                {
                    "tldr": {"paragraphs": ["digest body"]},
                    "focus": {"items": ["question", "c1"]},
                    "basis": {"items": ["m1"]},
                    "analysis": {"items": ["r1"]},
                    "limits": {"items": ["l1"]},
                },
            )
            runtime_db.store_digest_section_summaries(
                connection,
                [{"position": 1, "source_heading": "Title", "items": ["section summary"]}],
            )
            runtime_db.store_reference_items(
                connection,
                [
                    {
                        "ref_index": 0,
                        "author": ["Smith"],
                        "title": "Paper A",
                        "year": 2020,
                        "raw": "[1] Smith",
                        "confidence": 0.9,
                    }
                ],
            )
            runtime_db.store_section_scope(
                connection,
                scope_key="citation_scope",
                section_title="Introduction",
                line_start=1,
                line_end=4,
            )
            runtime_db.store_citation_workset_items(
                connection,
                [
                    {
                        "ref_index": 0,
                        "ref_number": 1,
                        "mention_count": 1,
                        "mentions": citation_mentions(),
                        "reference": {"author": ["Smith"], "title": "Paper A", "year": 2020},
                        "batch_hint": 0,
                    }
                ],
            )
            runtime_db.store_citation_mentions(
                connection,
                citation_mentions() if mentions is None else mentions,
            )
            runtime_db.store_citation_items(
                connection,
                [
                    {
                        "ref_index": 0,
                        "function": "background",
                        "summary": "summary",
                        "topic": "technical background",
                        "usage": "Used to establish the technical background for the method.",
                        "role_in_context": "background motivation",
                        "key_reference_reason": "Only key reference in the fixture.",
                        "keywords": ["transformer", "background"],
                        "confidence": 0.9,
                    }
                ],
            )
            runtime_db.store_citation_timeline(
                connection,
                {
                    "early": {"summary": "early summary", "ref_indexes": [0]},
                    "mid": {"summary": "mid summary", "ref_indexes": []},
                    "recent": {"summary": "recent summary", "ref_indexes": []},
                },
            )
            runtime_db.store_citation_summary(
                connection,
                "global citation summary",
                {
                    "research_threads": [
                        "technical background leading into the method",
                        "comparison with neighboring routes",
                    ],
                    "argument_shape": [
                        "lay out the background",
                        "contrast neighboring routes",
                    ],
                    "key_ref_indexes": [0],
                },
            )
            runtime_db.store_literature_matching_metadata(
                connection,
                {
                    "schema": "literature_matching_metadata.v1",
                    "key_terms": ["paper summarization"],
                    "methods": ["structured digest"],
                    "problems": ["literature discovery"],
                    "datasets": [],
                    "exclude_terms": [],
                },
            )
            runtime_db.store_literature_score(
                connection,
                {
                    "schema": "literature_score.v2",
                    "rubric_id": rubric["rubric_id"],
                    "literature_classification": classification,
                    "overall_score": 100.0,
                    "confidence": 0.9,
                    "confidence_adjusted_score": 90.0,
                    "dimensions": [
                        {
                            "dimension_key": dimension["dimension_key"],
                            "name": dimension["name"],
                            "configured_weight": dimension["weight"],
                            "effective_weight": dimension["weight"],
                            "raw_score": sum(criterion["max_score"] for criterion in dimension["criteria"]),
                            "applicable_max_score": sum(criterion["max_score"] for criterion in dimension["criteria"]),
                            "score": 100.0,
                            "confidence": 0.9,
                            "summary": "Fixture score summary.",
                            "criteria": [
                                {
                                    "criterion_key": criterion["criterion_key"],
                                    "name": criterion["name"],
                                    "status": "scored",
                                    "score": criterion["max_score"],
                                    "max_score": criterion["max_score"],
                                    "reason": "Fixture evidence.",
                                    "evidence": [],
                                }
                                for criterion in dimension["criteria"]
                            ],
                        }
                        for dimension in rubric["dimensions"]
                    ],
                },
            )
            runtime_db.store_action_receipt(connection, action_name="persist_literature_score", stage="stage_4_scoring")
            runtime_db.store_action_receipt(connection, action_name="persist_reference_metadata_enrichment", stage="stage_5_references")
            for action_name in (
                "prepare_citation_workset",
                "persist_citation_semantics",
                "persist_citation_timeline",
                "persist_citation_summary",
            ):
                runtime_db.store_action_receipt(connection, action_name=action_name, stage="stage_6_citation")
            connection.commit()
        return db_path

    def run_finalize(self, db_path: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                sys.executable,
                str(RUN_ANALYSIS),
                "finalize_outputs",
                "--db-path",
                str(db_path),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )

    def test_render_outputs_include_optional_report_path(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            db_path = self._prepare_finalizable_db(root)

            result = self.run_finalize(db_path)
            self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", errors="replace"))
            payload = json.loads(result.stdout.decode("utf-8"))
            self.assertIn("citation_analysis_report_path", payload)
            self.assertIn("literature_matching_metadata_path", payload)
            self.assertIn("literature_score_path", payload)
            report_path = Path(str(payload["citation_analysis_report_path"]))
            digest_path = Path(str(payload["digest_path"]))
            matching_path = Path(str(payload["literature_matching_metadata_path"]))
            score_path = Path(str(payload["literature_score_path"]))
            references_json = json.loads(Path(str(payload["references_path"])).read_text(encoding="utf-8"))
            citation_json = json.loads(Path(str(payload["citation_analysis_path"])).read_text(encoding="utf-8"))
            matching_json = json.loads(matching_path.read_text(encoding="utf-8"))
            validate(instance=references_json, schema=json.loads((RENDER_SCHEMAS / "references.schema.json").read_text(encoding="utf-8")))
            validate(
                instance=citation_json,
                schema=json.loads((RENDER_SCHEMAS / "citation_analysis.schema.json").read_text(encoding="utf-8")),
            )
            validate(
                instance=matching_json,
                schema=json.loads((RENDER_SCHEMAS / "literature_matching_metadata.schema.json").read_text(encoding="utf-8")),
            )
            self.assertTrue(report_path.exists())
            self.assertTrue(digest_path.exists())
            self.assertTrue(matching_path.exists())
            self.assertTrue(score_path.exists())
            digest_text = digest_path.read_text(encoding="utf-8")
            self.assertIn("digest body", digest_text)

            self.assertEqual(references_json["schema"], "source_reference_artifact.v1")
            reference_id = references_json["references"][0]["sourceReferenceId"]
            self.assertEqual(references_json["references"][0]["bibliography"]["title"], "Paper A")

            self.assertEqual(citation_json["schema"], "citation_analysis_artifact.v1")
            self.assertNotIn("report_md", citation_json)
            self.assertNotIn("ref_index", citation_json["items"][0])
            self.assertEqual(citation_json["summary"], "global citation summary")
            self.assertEqual(citation_json["items"][0]["sourceReferenceId"], reference_id)
            self.assertEqual(citation_json["items"][0]["topic"], "technical background")
            self.assertEqual(citation_json["items"][0]["keywords"], ["transformer", "background"])
            self.assertEqual(citation_json["items"][0]["role_in_context"], "background motivation")
            self.assertEqual(citation_json["items"][0]["key_reference_reason"], "Only key reference in the fixture.")
            self.assertEqual(citation_json["timeline"]["early"]["sourceReferenceIds"], [reference_id])
            self.assertEqual(citation_json["timeline"]["mid"]["sourceReferenceIds"], [])
            self.assertEqual(citation_json["timeline"]["recent"]["sourceReferenceIds"], [])
            self.assertEqual(citation_json["unresolved"], [])

            report_text = report_path.read_text(encoding="utf-8")
            self.assertIn("global citation summary", report_text)
            self.assertIn("transformer", report_text)
            self.assertEqual(matching_json["schema"], "literature_matching_metadata.v1")
            self.assertEqual(matching_json["key_terms"], ["paper summarization"])

    def test_render_validation_failure_preserves_existing_public_artifacts(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            mentions = citation_mentions()
            unreferenced = {
                **mentions[0],
                "mention_id": "m00002",
                "marker": "[2]",
                "line_start": 3,
                "line_end": 3,
            }
            db_path = self._prepare_finalizable_db(root, mentions=[*mentions, unreferenced])
            preserved = {
                "references.json": "keep references",
                "citation_analysis.json": "keep citation",
                "literature_matching_metadata.json": "keep matching",
            }
            for name, content in preserved.items():
                (root / name).write_text(content, encoding="utf-8")

            result = self.run_finalize(db_path)
            self.assertEqual(result.returncode, 2, result.stderr.decode("utf-8", errors="replace"))
            payload = json.loads(result.stdout.decode("utf-8"))
            self.assertEqual(payload["error"]["code"], "citation_report_failed")
            for name, content in preserved.items():
                self.assertEqual((root / name).read_text(encoding="utf-8"), content, name)

    def test_json_render_validates_the_rendered_object_not_the_context(self):
        load_runtime_modules()
        from analysis_runtime import deterministic_core

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "incomplete.json.j2").write_text(
                '{"schema": "source_reference_artifact.v1"}', encoding="utf-8"
            )
            valid_context = {"schema": "source_reference_artifact.v1", "references": []}
            with patch.object(deterministic_core, "TEMPLATES_DIR", root):
                with self.assertRaises(ValidationError):
                    deterministic_core._render_json(
                        "incomplete.json.j2", valid_context, "references.schema.json"
                    )

    def test_invalid_matching_artifact_does_not_replace_files_or_registry(self):
        _, runtime_db = load_runtime_modules()
        valid = {
            "schema": "literature_matching_metadata.v1",
            "key_terms": [], "methods": [], "problems": [], "datasets": [], "exclude_terms": [],
        }
        cases = {
            "missing": {key: value for key, value in valid.items() if key != "methods"},
            "wrong_schema": {**valid, "schema": "other.v1"},
            "wrong_type": {**valid, "methods": "interviews"},
            "wrong_item_type": {**valid, "methods": [1]},
            "unknown": {**valid, "unexpected": True},
            "wrapper": {"literature_matching_metadata": valid},
            **{
                f"oversized_{key}": {**valid, key: ["term"] * (limit + 1)}
                for key, limit in (("key_terms", 12), ("methods", 8), ("problems", 8), ("datasets", 8), ("exclude_terms", 6))
            },
        }
        for name, metadata in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                db_path = self._prepare_finalizable_db(root)
                with runtime_db.connect_db(db_path) as connection:
                    runtime_db.store_literature_matching_metadata(connection, metadata)
                    before = runtime_db.fetch_artifact_registry(connection)
                    connection.commit()
                preserved = {
                    filename: f"existing {filename}"
                    for filename in ("references.json", "citation_analysis.json", "literature_matching_metadata.json")
                }
                for filename, contents in preserved.items():
                    (root / filename).write_text(contents, encoding="utf-8")
                result = self.run_finalize(db_path)
                self.assertEqual(result.returncode, 2, result.stdout.decode("utf-8"))
                self.assertEqual(json.loads(result.stdout)["error"]["code"], "citation_report_failed")
                for filename, contents in preserved.items():
                    self.assertEqual((root / filename).read_text(encoding="utf-8"), contents)
                with runtime_db.connect_db(db_path) as connection:
                    self.assertEqual(runtime_db.fetch_artifact_registry(connection), before)


if __name__ == "__main__":
    unittest.main()
