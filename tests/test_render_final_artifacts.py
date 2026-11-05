import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
ANALYSIS_SCRIPTS = REPO_ROOT / "literature-analysis" / "scripts"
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


class RenderFinalArtifactsTests(unittest.TestCase):
    def test_render_outputs_include_optional_report_path(self):
        profiles, runtime_db = load_runtime_modules()

        with tempfile.TemporaryDirectory() as td:
            source_path = Path(td) / "paper.md"
            normalized_source = "# Title\n"
            source_path.write_text(normalized_source, encoding="utf-8")
            db_path = Path(td) / ".literature_analysis_tmp" / "literature_analysis.db"
            runtime_db.initialize_database(db_path)

            with runtime_db.connect_db(db_path) as connection:
                runtime_db.set_runtime_input(connection, "source_path", str(source_path))
                runtime_db.set_runtime_input(connection, "working_dir", str(Path(td)))
                runtime_db.set_runtime_input(connection, "tmp_dir", str(db_path.parent))
                runtime_db.set_runtime_input(connection, "db_path", str(db_path))
                runtime_db.set_runtime_input(connection, "result_json_path", str(Path(td) / "literature-analysis.result.json"))
                runtime_db.set_runtime_input(connection, "output_dir", str(Path(td)))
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
                            "mentions": [
                                {
                                    "mention_id": "m00001",
                                    "marker": "[1]",
                                    "style": "numeric",
                                    "line_start": 2,
                                    "line_end": 2,
                                    "snippet": "snippet",
                                }
                            ],
                            "reference": {"author": ["Smith"], "title": "Paper A", "year": 2020},
                            "batch_hint": 0,
                        }
                    ],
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
                            "keywords": ["transformer", "background"],
                            "is_key_reference": True,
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

            result = subprocess.run(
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
            self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", errors="replace"))
            payload = json.loads(result.stdout.decode("utf-8"))
            self.assertIn("citation_analysis_report_path", payload)
            self.assertIn("literature_matching_metadata_path", payload)
            self.assertIn("literature_score_path", payload)
            report_path = Path(str(payload["citation_analysis_report_path"]))
            digest_path = Path(str(payload["digest_path"]))
            matching_path = Path(str(payload["literature_matching_metadata_path"]))
            score_path = Path(str(payload["literature_score_path"]))
            citation_json = json.loads(Path(str(payload["citation_analysis_path"])).read_text(encoding="utf-8"))
            matching_json = json.loads(matching_path.read_text(encoding="utf-8"))
            self.assertTrue(report_path.exists())
            self.assertTrue(digest_path.exists())
            self.assertTrue(matching_path.exists())
            self.assertTrue(score_path.exists())
            digest_text = digest_path.read_text(encoding="utf-8")
            self.assertIn("## TL;DR", digest_text)
            self.assertIn("digest body", digest_text)
            self.assertIn("## 研究问题与贡献", digest_text)
            self.assertEqual(citation_json["summary"], "global citation summary")
            self.assertEqual(report_path.read_text(encoding="utf-8"), citation_json["report_md"])
            self.assertIn("summary", citation_json["report_md"])
            self.assertIn("关键文献", citation_json["report_md"])
            self.assertIn("时间线分析", citation_json["report_md"])
            self.assertIn("关键词", citation_json["report_md"])
            self.assertEqual(citation_json["items"][0]["topic"], "technical background")
            self.assertEqual(citation_json["items"][0]["keywords"], ["transformer", "background"])
            self.assertTrue(citation_json["items"][0]["is_key_reference"])
            self.assertIn("timeline", citation_json)
            self.assertEqual(matching_json["schema"], "literature_matching_metadata.v1")
            self.assertEqual(matching_json["key_terms"], ["paper summarization"])


if __name__ == "__main__":
    unittest.main()
