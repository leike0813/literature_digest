import sys
import tempfile
import unittest
import uuid
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
ANALYSIS_SCRIPTS = REPO_ROOT / "literature-analysis" / "scripts"


def load_runtime_db_module():
    scripts_path = str(ANALYSIS_SCRIPTS)
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    from analysis_runtime import runtime_db  # noqa: PLC0415

    return runtime_db


def load_profiles_module():
    scripts_path = str(ANALYSIS_SCRIPTS)
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
    from analysis_runtime import profiles  # noqa: PLC0415

    return profiles


class RuntimeDbTests(unittest.TestCase):
    def test_initialize_database_seeds_workflow_state(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            self.assertTrue(db_path.exists())
            with runtime_db.connect_db(db_path) as connection:
                state = runtime_db.fetch_workflow_state(connection)
                self.assertEqual(state["current_stage"], "stage_0_bootstrap")
                self.assertEqual(state["current_substep"], "confirm_runtime_paths")
                self.assertEqual(state["next_action"], "confirm_runtime_paths")

    def test_source_identity_and_reference_api_audit_round_trip(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_analysis_tmp" / "literature_analysis.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.store_source_identity(
                    connection,
                    {
                        "canonical_identifier": "DOI:10.1000/source",
                        "identifier_kind": "doi",
                        "identifier_value": "10.1000/source",
                        "evidence_quote": "doi:10.1000/source",
                        "line_start": 2,
                        "line_end": 2,
                    },
                )
                runtime_db.store_reference_api_fetch(
                    connection,
                    canonical_identifier="DOI:10.1000/source",
                    provider="crossref",
                    status="succeeded",
                    http_status=200,
                    response={"reference": [{"key": "r1"}]},
                    response_sha256="abc123",
                    error=None,
                )
                runtime_db.store_reference_api_resolutions(
                    connection,
                    [
                        {
                            "entry_index": 0,
                            "status": "accepted",
                            "reason": "matched",
                            "providers": ["crossref"],
                            "provider_record_ids": ["r1"],
                            "match_basis": "title",
                            "match_score": 0.99,
                            "item": {"ref_index": 0, "title": "Paper"},
                        }
                    ],
                )
                connection.commit()

                identity = runtime_db.fetch_source_identity(connection)
                fetch = runtime_db.fetch_reference_api_fetch(
                    connection,
                    canonical_identifier="DOI:10.1000/source",
                    provider="crossref",
                )
                resolutions = runtime_db.fetch_reference_api_resolutions(connection)

                self.assertEqual(identity["identifier_value"], "10.1000/source")
                self.assertEqual(fetch["response"]["reference"][0]["key"], "r1")
                self.assertEqual(resolutions[0]["item"]["title"], "Paper")

                runtime_db.clear_reference_api_resolutions(connection)
                self.assertEqual(runtime_db.fetch_reference_api_resolutions(connection), [])
                self.assertIsNotNone(
                    runtime_db.fetch_reference_api_fetch(
                        connection,
                        canonical_identifier="DOI:10.1000/source",
                        provider="crossref",
                    )
                )

    def test_runtime_diagnostics_are_active_only_and_aggregated(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.add_runtime_warning(connection, "reference_pattern_ambiguous: entry_index=1")
                runtime_db.add_runtime_warning(connection, "reference_pattern_ambiguous: entry_index=2")
                runtime_db.add_runtime_warning(connection, "digest_undercoverage")
                runtime_db.set_runtime_error(connection, "references_stage_failed", "old failure", "stage_5_references")
                connection.commit()

                payload = runtime_db.build_public_output_payload(connection)
                self.assertIn("reference_pattern_ambiguous: 2 entries", payload["warnings"])
                self.assertIn("digest_undercoverage", payload["warnings"])
                self.assertEqual(payload["error"]["code"], "references_stage_failed")

                runtime_db.resolve_runtime_errors(connection, stage="stage_5_references")
                runtime_db.resolve_runtime_warnings(connection, warning_prefix="reference_pattern_ambiguous")
                connection.commit()
                payload = runtime_db.build_public_output_payload(connection)
                self.assertEqual(payload["error"], {})
                self.assertNotIn("reference_pattern_ambiguous: 2 entries", payload["warnings"])
                self.assertIn("digest_undercoverage", payload["warnings"])

    def test_reference_quality_issue_helpers_track_active_status(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.replace_reference_quality_issues(
                    connection,
                    [
                        {
                            "entry_index": 0,
                            "ref_index": 0,
                            "severity": "hard_block",
                            "reason_code": "bare_identifier_or_url_title",
                            "field": "title",
                            "current_value": "https://doi.org/10.1000/xyz",
                            "raw_excerpt": "raw",
                            "recommendation": "recover title",
                        },
                        {
                            "entry_index": 1,
                            "ref_index": 1,
                            "severity": "warning",
                            "reason_code": "missing_year",
                            "field": "year",
                            "current_value": "",
                            "raw_excerpt": "raw",
                            "recommendation": "recover year",
                        },
                    ],
                )
                connection.commit()

                active = runtime_db.fetch_active_reference_quality_issues(connection)
                self.assertEqual([issue["reason_code"] for issue in active], ["bare_identifier_or_url_title", "missing_year"])
                self.assertEqual(len(runtime_db.fetch_active_reference_quality_issues(connection, severity="warning")), 1)

                runtime_db.resolve_reference_quality_issues(connection, issue_ids=[active[1]["issue_id"]], status="accepted")
                connection.commit()
                active_after_accept = runtime_db.fetch_active_reference_quality_issues(connection)
                self.assertEqual([issue["reason_code"] for issue in active_after_accept], ["bare_identifier_or_url_title"])

                runtime_db.replace_reference_quality_issues(connection, [])
                connection.commit()
                self.assertEqual(runtime_db.fetch_active_reference_quality_issues(connection), [])

    def test_reference_preprocess_quality_and_decision_helpers(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            quality = {
                "schema": "reference_preprocess_quality.v1",
                "preprocess_version": "line-first-v171",
                "metrics": {"fallback_best_ratio": 1.0},
                "thresholds": {},
                "triggered_signals": ["fallback_best_ratio", "year_ratio", "numbering_anomaly", "empty_title_ratio"],
                "trigger_count": 4,
                "trigger_min": 4,
                "file_quality_low": True,
            }
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.store_reference_preprocess_quality(connection, quality)
                runtime_db.store_reference_extraction_decision(
                    connection,
                    status="abandoned",
                    reason="too noisy",
                    quality=quality,
                )
                connection.commit()

                self.assertEqual(runtime_db.fetch_reference_preprocess_quality(connection)["preprocess_version"], "line-first-v171")
                decision = runtime_db.fetch_reference_extraction_decision(connection)
                self.assertEqual(decision["status"], "abandoned")
                self.assertTrue(runtime_db.is_reference_extraction_abandoned(connection))

    def test_reference_metadata_enrichment_workset_helpers(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.store_reference_metadata_enrichment_workset(
                    connection,
                    [
                        {
                            "ref_index": 0,
                            "locked_reference": {"title": "Paper", "year": 2020},
                            "existing_metadata": {"DOI": "10.1000/example"},
                            "metadata_context_text": "Journal, 12(3), 45-67.",
                            "allowed_fields": ["DOI", "pages"],
                            "batch_index": 0,
                            "status": "pending",
                            "evidence_note": "",
                        }
                    ],
                )
                connection.commit()

                workset = runtime_db.fetch_reference_metadata_enrichment_workset(connection)
                self.assertEqual(workset[0]["ref_index"], 0)
                self.assertEqual(workset[0]["existing_metadata"]["DOI"], "10.1000/example")
                self.assertEqual(workset[0]["allowed_fields"], ["DOI", "pages"])

                runtime_db.update_reference_metadata_enrichment_statuses(
                    connection,
                    {0: {"status": "confirmed_existing", "evidence_note": "checked"}},
                )
                connection.commit()
                updated = runtime_db.fetch_reference_metadata_enrichment_workset(connection)
                self.assertEqual(updated[0]["status"], "confirmed_existing")
                self.assertEqual(updated[0]["evidence_note"], "checked")

    def test_store_and_fetch_final_payload_data(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.set_runtime_input(connection, "language", "zh-CN")
                runtime_db.set_runtime_input(connection, "tmp_dir", str(db_path.parent))
                runtime_db.store_source_document(
                    connection,
                    doc_key="normalized_source",
                    content="# Title\n\n# Introduction\nText\n",
                    metadata={},
                )
                connection.commit()
                classification = {
                    "disciplines": ["computer science"],
                    "profile_id": "quantitative_empirical",
                    "confidence": "high",
                    "reason": "Fixture uses quantitative evaluation.",
                }
                profiles = load_profiles_module()
                classified, code = profiles.persist_classification(
                    db_path,
                    {"literature_classification": classification},
                )
                self.assertEqual(code, 0, classified)
                runtime_db.store_digest_slots(
                    connection,
                    {
                        "tldr": {"paragraphs": ["digest body"]},
                        "focus": {"items": ["question", "c1", "c2"]},
                        "basis": {"items": ["m1"]},
                        "analysis": {"items": ["r1"]},
                        "limits": {"items": ["l1"]},
                    },
                )
                runtime_db.store_digest_section_summaries(
                    connection,
                    [
                        {
                            "position": 1,
                            "source_heading": "Introduction",
                            "items": ["summary point"],
                        }
                    ],
                )
                runtime_db.store_section_scope(
                    connection,
                    scope_key="citation_scope",
                    section_title="Introduction",
                    line_start=1,
                    line_end=8,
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
                            "confidence": 0.8,
                        }
                    ],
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
                            "usage": "Used to establish the technical background of the method.",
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
                            "comparison against neighboring routes",
                        ],
                        "argument_shape": [
                            "lay out the background",
                            "contrast neighboring routes",
                        ],
                        "key_ref_indexes": [0],
                    },
                )
                runtime_db.store_citation_unmapped_mentions(
                    connection,
                    [
                        {
                            "mention_id": "m00002",
                            "marker": "(Brown, 2019)",
                            "style": "author-year",
                            "line_start": 3,
                            "line_end": 3,
                            "snippet": "snippet",
                            "reason": "ambiguous",
                        }
                    ],
                )
                runtime_db.store_literature_matching_metadata(
                    connection,
                    {
                        "schema": "literature_matching_metadata.v1",
                        "key_terms": ["paper summarization"],
                        "methods": ["structured digest"],
                        "problems": ["literature discovery"],
                        "datasets": [],
                        "exclude_terms": ["unrelated retrieval"],
                    },
                )
                payload = runtime_db.fetch_citation_payload(connection)
                digest_context = runtime_db.build_digest_render_context(connection)
                references_context = runtime_db.build_references_render_context(connection)
                citation_context = runtime_db.build_citation_render_context(connection)
                report_context = runtime_db.build_citation_report_render_context(connection)
                matching_context = runtime_db.build_literature_matching_metadata_render_context(connection)
                self.assertEqual(payload["meta"]["scope"]["section_title"], "Introduction")
                self.assertEqual(payload["summary"], "global citation summary")
                self.assertIn("timeline", payload)
                self.assertEqual(len(payload["items"]), 1)
                self.assertEqual(len(payload["unmapped_mentions"]), 1)
                self.assertNotIn("report_md", payload)
                self.assertEqual(digest_context["language"], "zh-CN")
                self.assertEqual(digest_context["digest_slots"]["tldr"]["paragraphs"], ["digest body"])
                self.assertEqual(digest_context["section_summaries"][0]["source_heading"], "Introduction")
                references_artifact = references_context["source_reference_artifact"]
                self.assertEqual(references_artifact["schema"], "source_reference_artifact.v1")
                self.assertEqual(references_artifact["references"][0]["bibliography"]["title"], "Paper A")
                citation_artifact = citation_context["citation_analysis"]
                self.assertEqual(citation_artifact["schema"], "citation_analysis_artifact.v1")
                self.assertNotIn("report_md", citation_artifact)
                self.assertEqual(citation_artifact["summary"], "global citation summary")
                citation_item = citation_artifact["items"][0]
                self.assertEqual(citation_item["sourceReferenceId"], references_artifact["references"][0]["sourceReferenceId"])
                self.assertEqual(citation_item["topic"], "technical background")
                self.assertEqual(
                    citation_item["usage"],
                    "Used to establish the technical background of the method.",
                )
                self.assertEqual(citation_item["keywords"], ["transformer", "background"])
                self.assertIsNone(citation_item["role_in_context"])
                self.assertIsNone(citation_item["key_reference_reason"])
                self.assertEqual(
                    citation_artifact["timeline"]["early"]["sourceReferenceIds"],
                    [references_artifact["references"][0]["sourceReferenceId"]],
                )
                self.assertEqual(citation_artifact["timeline"]["mid"]["sourceReferenceIds"], [])
                unresolved_mentions = citation_artifact["unresolved"]
                self.assertEqual([mention["mention_id"] for mention in unresolved_mentions], ["m00002"])
                self.assertEqual(unresolved_mentions[0]["reason"], "ambiguous")
                self.assertIsNone(unresolved_mentions[0]["ref_number_hint"])
                self.assertEqual(report_context["scope"]["section_title"], "Introduction")
                self.assertEqual(report_context["summary"], "global citation summary")
                self.assertEqual(report_context["grouped_items"][0]["function_label"], "Background")
                self.assertEqual(report_context["summary_basis"]["key_ref_indexes"], [0])
                self.assertEqual(report_context["key_references"][0]["citation_label"], "[1]")
                self.assertEqual(report_context["key_references"][0]["author_year_label"], "Smith, 2020")
                self.assertEqual(report_context["key_references"][0]["title"], "Paper A")
                self.assertEqual(report_context["timeline"]["early"]["ref_indexes"], [0])
                self.assertEqual(report_context["grouped_items"][0]["items"][0]["keywords"], ["transformer", "background"])
                self.assertEqual(matching_context["literature_matching_metadata"]["schema"], "literature_matching_metadata.v1")
                self.assertEqual(matching_context["literature_matching_metadata"]["key_terms"], ["paper summarization"])

    def test_reference_source_ids_survive_updates_and_reopen(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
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
                        },
                        {
                            "ref_index": 1,
                            "author": ["Jones"],
                            "title": "Paper B",
                            "year": 2021,
                            "raw": "[2] Jones",
                            "confidence": 0.8,
                            "sourceReferenceId": "explicit-reference-id",
                        },
                    ],
                )
                connection.commit()

                generated_id = runtime_db.fetch_reference_items(connection)[0]["sourceReferenceId"]
                self.assertNotEqual(generated_id, "0")
                uuid.UUID(generated_id)
                self.assertEqual(
                    runtime_db.fetch_reference_items(connection)[1]["sourceReferenceId"],
                    "explicit-reference-id",
                )

                runtime_db.store_reference_items(
                    connection,
                    [
                        {
                            "ref_index": 0,
                            "author": ["Smith"],
                            "title": "Paper A revised",
                            "year": 2020,
                            "raw": "[1] Smith",
                            "confidence": 0.95,
                            "metadata": {"DOI": "10.1000/a"},
                        },
                        {
                            "ref_index": 1,
                            "author": ["Jones"],
                            "title": "Paper B",
                            "year": 2021,
                            "raw": "[2] Jones",
                            "confidence": 0.8,
                        },
                    ],
                )
                connection.commit()
                updated = runtime_db.fetch_reference_items(connection)
                self.assertEqual(updated[0]["sourceReferenceId"], generated_id)
                self.assertEqual(updated[1]["sourceReferenceId"], "explicit-reference-id")

                references = runtime_db.build_references_render_context(connection)["source_reference_artifact"]["references"]
                self.assertEqual(
                    [reference["sourceReferenceId"] for reference in references],
                    [generated_id, "explicit-reference-id"],
                )
                self.assertEqual(references[0]["bibliography"]["title"], "Paper A revised")
                self.assertEqual(references[0]["matching"], {"DOI": "10.1000/a"})

            with runtime_db.connect_db(db_path) as connection:
                reopened = runtime_db.fetch_reference_items(connection)
                self.assertEqual(
                    [item["sourceReferenceId"] for item in reopened],
                    [generated_id, "explicit-reference-id"],
                )

    def test_reference_source_ids_backfill_legacy_rows_once(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
                connection.execute(
                    """
                    INSERT INTO reference_items (
                        ref_index, author_json, title, year, raw, confidence, metadata_json, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        0,
                        '["Smith"]',
                        "Legacy Paper",
                        2020,
                        "[1] Smith",
                        0.9,
                        '{"DOI": "10.1000/legacy"}',
                        "2026-01-01T00:00:00Z",
                    ),
                )
                connection.commit()

                backfilled = runtime_db.build_references_render_context(connection)["source_reference_artifact"]["references"]
                backfilled_id = backfilled[0]["sourceReferenceId"]
                uuid.UUID(backfilled_id)
                self.assertEqual(backfilled[0]["matching"], {"DOI": "10.1000/legacy"})
                persisted = runtime_db.fetch_reference_items(connection)[0]
                self.assertEqual(persisted["sourceReferenceId"], backfilled_id)

                repeated = runtime_db.build_references_render_context(connection)["source_reference_artifact"]["references"]
                self.assertEqual(repeated[0]["sourceReferenceId"], backfilled_id)

            with runtime_db.connect_db(db_path) as connection:
                reopened = runtime_db.build_references_render_context(connection)["source_reference_artifact"]["references"]
                self.assertEqual(reopened[0]["sourceReferenceId"], backfilled_id)

    def test_store_reference_items_rejects_invalid_identity_without_replacing_rows(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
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
                        },
                        {
                            "ref_index": 1,
                            "author": ["Jones"],
                            "title": "Paper B",
                            "year": 2021,
                            "raw": "[2] Jones",
                            "confidence": 0.8,
                        },
                    ],
                )
                connection.commit()
                before = runtime_db.fetch_reference_items(connection)
                first_id = before[0]["sourceReferenceId"]

                invalid_batches = {
                    "conflicting_surviving_id": [
                        {**before[0], "title": "Overwritten", "sourceReferenceId": "different-id"}
                    ],
                    "duplicate_id": [
                        before[0],
                        {**before[1], "ref_index": 2, "sourceReferenceId": first_id},
                    ],
                    "blank_id": [{**before[0], "sourceReferenceId": "   "}],
                    "oversized_id": [{**before[0], "sourceReferenceId": "x" * 513}],
                }
                for label, batch in invalid_batches.items():
                    with self.subTest(case=label), self.assertRaises(ValueError):
                        runtime_db.store_reference_items(connection, batch)
                    self.assertEqual(runtime_db.fetch_reference_items(connection), before)

    def test_reference_identity_generation_restarts_after_explicit_clear(self):
        runtime_db = load_runtime_db_module()
        items = [
            {
                "ref_index": 0,
                "author": ["Smith"],
                "title": "Paper A",
                "year": 2020,
                "raw": "[1] Smith",
                "confidence": 0.9,
            }
        ]
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.store_reference_items(connection, items)
                connection.commit()
                original_id = runtime_db.fetch_reference_items(connection)[0]["sourceReferenceId"]

                runtime_db.store_reference_items(connection, [])
                connection.commit()
                self.assertEqual(runtime_db.fetch_reference_items(connection), [])
                self.assertEqual(
                    runtime_db.build_references_render_context(connection)["source_reference_artifact"]["references"],
                    [],
                )

                runtime_db.store_reference_items(connection, items)
                connection.commit()
                replacement_id = runtime_db.fetch_reference_items(connection)[0]["sourceReferenceId"]
                self.assertNotEqual(replacement_id, original_id)
                uuid.UUID(replacement_id)

    def test_store_and_fetch_reference_parse_candidates(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.store_reference_parse_candidates(
                    connection,
                    [
                        {
                            "entry_index": 0,
                            "candidate_index": 0,
                            "pattern": "authors_colon_title_in_year",
                            "author_text": "Gu, J., Bradbury, J.",
                            "author_candidates": ["Gu, J.", "Bradbury, J."],
                            "title_candidate": "Non-autoregressive neural machine translation",
                            "container_candidate": "ICLR",
                            "year_candidate": 2018,
                            "confidence": 0.9,
                            "metadata": {"split_basis": "authors before colon"},
                        }
                    ],
                )
                fetched = runtime_db.fetch_reference_parse_candidates(connection)
                self.assertEqual(len(fetched), 1)
                self.assertEqual(fetched[0]["pattern"], "authors_colon_title_in_year")
                self.assertEqual(fetched[0]["author_candidates"], ["Gu, J.", "Bradbury, J."])
                self.assertEqual(fetched[0]["metadata"]["split_basis"], "authors before colon")

    def test_author_year_items_receive_stable_synthetic_labels(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.set_runtime_input(connection, "language", "en-US")
                runtime_db.store_section_scope(
                    connection,
                    scope_key="citation_scope",
                    section_title="Related Work",
                    line_start=1,
                    line_end=12,
                )
                runtime_db.store_citation_workset_items(
                    connection,
                    [
                        {
                            "ref_index": 1,
                            "ref_number": None,
                            "mention_count": 1,
                            "mentions": [{"mention_id": "m2", "marker": "(Brown, 2018)", "style": "author-year", "line_start": 5, "line_end": 5, "snippet": "snippet"}],
                            "reference": {"author": ["Brown"], "title": "Paper B", "year": 2018, "citation_label": None},
                            "batch_hint": 0,
                        },
                        {
                            "ref_index": 0,
                            "ref_number": None,
                            "mention_count": 1,
                            "mentions": [{"mention_id": "m1", "marker": "(Adams, 2016)", "style": "author-year", "line_start": 2, "line_end": 2, "snippet": "snippet"}],
                            "reference": {"author": ["Adams"], "title": "Paper A", "year": 2016, "citation_label": "null"},
                            "batch_hint": 0,
                        },
                        {
                            "ref_index": 2,
                            "ref_number": None,
                            "mention_count": 1,
                            "mentions": [{"mention_id": "m3", "marker": "[DCLT18]", "style": "citation-label", "line_start": 8, "line_end": 8, "snippet": "snippet"}],
                            "reference": {"author": ["Devlin"], "title": "Bert", "year": 2018, "citation_label": "DCLT18"},
                            "batch_hint": 0,
                        },
                    ],
                )
                runtime_db.store_citation_items(
                    connection,
                    [
                        {"ref_index": 0, "function": "historical", "summary": "summary a", "topic": "topic a", "usage": "usage a", "keywords": ["history"], "is_key_reference": False, "confidence": 0.9},
                        {"ref_index": 1, "function": "background", "summary": "summary b", "topic": "topic b", "usage": "usage b", "keywords": ["background"], "is_key_reference": False, "confidence": 0.9},
                        {"ref_index": 2, "function": "background", "summary": "summary c", "topic": "topic c", "usage": "usage c", "keywords": ["label"], "is_key_reference": False, "confidence": 0.9},
                    ],
                )
                runtime_db.store_citation_timeline(
                    connection,
                    {
                        "early": {"summary": "early summary", "ref_indexes": [0]},
                        "mid": {"summary": "mid summary", "ref_indexes": [1]},
                        "recent": {"summary": "recent summary", "ref_indexes": [2]},
                    },
                )
                runtime_db.store_citation_summary(
                    connection,
                    "summary",
                    {"research_threads": ["thread a", "thread b"], "argument_shape": ["shape a", "shape b"], "key_ref_indexes": [0]},
                )
                payload = runtime_db.fetch_citation_payload(connection)
                labels = {item["ref_index"]: item["citation_label"] for item in payload["items"]}
                self.assertEqual(labels[0], "[AY-1]")
                self.assertEqual(labels[1], "[AY-2]")
                self.assertEqual(labels[2], "[DCLT18]")
                self.assertNotIn("[None]", labels.values())
                self.assertNotIn("[null]", labels.values())

    def test_store_and_delete_action_receipts(self):
        runtime_db = load_runtime_db_module()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / ".literature_digest_tmp" / "literature_digest.db"
            runtime_db.initialize_database(db_path)
            with runtime_db.connect_db(db_path) as connection:
                runtime_db.store_action_receipt(
                    connection,
                    action_name="prepare_citation_workset",
                    stage="stage_6_citation",
                    metadata={"resolved_items": 3},
                )
                runtime_db.store_action_receipt(
                    connection,
                    action_name="persist_citation_semantics",
                    stage="stage_6_citation",
                )
                receipts = runtime_db.fetch_action_receipts(connection)
                self.assertIn("prepare_citation_workset", receipts)
                self.assertEqual(receipts["prepare_citation_workset"]["metadata"]["resolved_items"], 3)
                self.assertTrue(runtime_db.has_action_receipt(connection, "persist_citation_semantics"))
                runtime_db.delete_action_receipts(connection, ["persist_citation_semantics"])
                receipts = runtime_db.fetch_action_receipts(connection)
                self.assertIn("prepare_citation_workset", receipts)
                self.assertNotIn("persist_citation_semantics", receipts)


if __name__ == "__main__":
    unittest.main()
