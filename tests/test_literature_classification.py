import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "literature-analysis" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from analysis_runtime import deterministic_core, gate_contract, profiles, runtime, runtime_db, stages


class ClassificationTests(unittest.TestCase):
    def initialize(self, root, score_only=False, language="en-US"):
        source = root / "paper.md"
        source.write_text("# Argument\nAn account of justice rests on autonomy.\n", encoding="utf-8")
        db = runtime.default_db_path(root)
        paths = runtime.initialize_runtime(
            working_dir=root, db_path=db, output_dir=root, source_path=source,
            language=language, model="test", score_only=score_only,
        )
        runtime.persist_default_templates(db_path=db, runtime_paths=paths, language=language)
        _, code = stages.normalize_source(
            source_path=source, db_path=db, runtime_paths=paths, language=language, model="test"
        )
        self.assertEqual(code, 0)
        return db, source, paths

    def classification(self, profile_id="conceptual_normative", confidence="high"):
        return {"literature_classification": {
            "disciplines": ["philosophy"], "profile_id": profile_id, "confidence": confidence,
            "reason": "The source develops a conceptual argument from normative premises.",
        }}

    def digest(self):
        return {"digest_slots": {
            "tldr": {"paragraphs": ["Justice is examined through autonomy."]},
            "focus": {"items": ["The account asks what justifies normative obligations."]},
            "basis": {"items": ["Autonomy is treated as a normative premise."]},
            "analysis": {"items": ["The argument links autonomy and justice."]},
            "limits": {"items": ["Alternative conceptions are not resolved."]},
        }, "section_summaries": [{"source_heading": "Argument", "items": ["The premise supports the account."]}]}

    def test_normal_and_score_only_require_classification_before_next_stage(self):
        for score_only in (False, True):
            with self.subTest(score_only=score_only), tempfile.TemporaryDirectory() as td:
                db, _, _ = self.initialize(Path(td), score_only)
                status = gate_contract.status_payload(db)
                self.assertEqual(status["next_action"], profiles.CLASSIFICATION_ACTION)
                self.assertEqual(len(status["profile_choices"]), 8)
                rejection, code = stages.persist_digest(db, self.digest())
                self.assertEqual(code, 2)
                self.assertEqual(rejection["error"]["code"], "classification_required")
                result, code = profiles.persist_classification(db, self.classification())
                self.assertEqual(code, 0)
                self.assertEqual(result["next_action"], "persist_literature_score" if score_only else "persist_analysis_plan")

    def test_invalid_classification_is_rejected_and_low_confidence_uses_general(self):
        with tempfile.TemporaryDirectory() as td:
            db, _, _ = self.initialize(Path(td))
            values = [None, [], {}, {"profile_id": "unknown"}]
            complete = self.classification()["literature_classification"]
            for field, value in (("profile_id", "unknown"), ("confidence", []), ("reason", " "), ("disciplines", [3])):
                values.append({**complete, field: value})
            for value in values:
                with self.subTest(value=value):
                    result, code = profiles.persist_classification(db, {"literature_classification": value})
                    self.assertEqual(code, 2)
                    self.assertEqual(result["error"]["code"], "classification_invalid")
            result, code = profiles.persist_classification(db, self.classification(confidence="low"))
            self.assertEqual(code, 0)
            self.assertEqual(result["literature_classification"]["profile_id"], "general")
            self.assertEqual(result["literature_classification"]["confidence"], "low")
            self.assertTrue(any("classification_low_confidence" in warning for warning in result["warnings"]))

    def test_idempotent_classification_preserves_work_and_changed_classification_invalidates_it(self):
        with tempfile.TemporaryDirectory() as td:
            db, _, _ = self.initialize(Path(td))
            profiles.persist_classification(db, self.classification())
            result, code = stages.persist_digest(db, self.digest())
            self.assertEqual(code, 0, result)
            with runtime_db.connect_db(db) as connection:
                runtime_db.store_literature_score(connection, {"rubric_id": "fixture"})
                runtime_db.store_action_receipt(connection, action_name="persist_literature_score", stage="stage_4_scoring")
                runtime_db.store_action_receipt(connection, action_name="render_and_validate", stage="stage_7_render_and_validate")
                runtime_db.register_artifact(connection, artifact_key="digest_path", path=Path(td)/"digest.md", is_required=True,
                                             media_type="text/markdown", source_table="digest_slots")
                connection.commit()
            profiles.persist_classification(db, self.classification())
            with runtime_db.connect_db(db) as connection:
                self.assertTrue(runtime_db.has_action_receipt(connection, "persist_digest"))
                self.assertIsNotNone(runtime_db.fetch_literature_score(connection))
            result, code = profiles.persist_classification(db, self.classification("interpretive_historical"))
            self.assertEqual(code, 0)
            self.assertEqual(result["next_action"], "persist_analysis_plan")
            with runtime_db.connect_db(db) as connection:
                self.assertFalse(runtime_db.has_action_receipt(connection, "persist_digest"))
                self.assertFalse(runtime_db.has_action_receipt(connection, "render_and_validate"))
                self.assertIsNone(runtime_db.fetch_literature_score(connection))
                self.assertFalse(runtime_db.fetch_artifact_registry(connection))
                self.assertEqual(runtime_db.fetch_digest_slots(connection)["tldr"]["paragraphs"], [])

    def test_normalization_and_unclassified_resume_cannot_reuse_completion(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            db, source, paths = self.initialize(root, True)
            profiles.persist_classification(db, self.classification())
            with runtime_db.connect_db(db) as connection:
                runtime_db.store_action_receipt(connection, action_name="render_score_only", stage="stage_7_render_and_validate")
                connection.execute("DROP TABLE literature_classification")
                connection.commit()
            self.assertEqual(gate_contract.status_payload(db)["next_action"], profiles.CLASSIFICATION_ACTION)
            profiles.persist_classification(db, self.classification())
            source.write_text("# Argument\nA changed account uses historical evidence.\n", encoding="utf-8")
            _, code = stages.normalize_source(source_path=source, db_path=db, runtime_paths=paths, language="en-US", model="test")
            self.assertEqual(code, 0)
            self.assertEqual(gate_contract.status_payload(db)["next_action"], profiles.CLASSIFICATION_ACTION)
            with runtime_db.connect_db(db) as connection:
                self.assertFalse(runtime_db.has_action_receipt(connection, "render_score_only"))
                self.assertIsNone(runtime_db.fetch_literature_classification(connection))

    def test_all_profile_digest_contexts_render_the_selected_language(self):
        for profile_id in profiles.PROFILE_IDS:
            for language in ("zh-CN", "en-US"):
                with self.subTest(profile_id=profile_id, language=language), tempfile.TemporaryDirectory() as td:
                    db, _, paths = self.initialize(Path(td), language=language)
                    profiles.persist_classification(db, self.classification(profile_id))
                    result, code = stages.persist_digest(db, self.digest())
                    self.assertEqual(code, 0, result)
                    with runtime_db.connect_db(db) as connection:
                        context = runtime_db.build_digest_render_context(connection)
                        selected = profiles.require_classification(connection)["profile"]
                    template = paths.tmp_dir / "templates" / "digest.runtime.md.j2"
                    rendered = deterministic_core._render_markdown(template.name, context, "digest.schema.json",
                                                                    ensure_trailing_newline=True, template_root=template.parent)
                    locale = "zh-CN" if language.startswith("zh") else "en-US"
                    headings = [item["heading"][locale] for item in selected["digest_sections"]]
                    positions = [rendered.index("## " + heading) for heading in headings]
                    self.assertEqual(positions, sorted(positions))
                    self.assertIn("Justice is examined", rendered)

    def test_other_languages_require_and_persist_all_translated_headings(self):
        with tempfile.TemporaryDirectory() as td:
            db, _, _ = self.initialize(Path(td), language="fr-FR")
            profiles.persist_classification(db, self.classification())
            result, code = stages.persist_digest(db, self.digest())
            self.assertEqual(code, 2)
            payload = self.digest()
            payload["heading_translations"] = dict(zip(
                ("tldr", "focus", "basis", "analysis", "limits", "section_summaries"),
                ("Résumé", "Question", "Concepts", "Argumentation", "Limites", "Par section"),
            ))
            result, code = stages.persist_digest(db, payload)
            self.assertEqual(code, 0, result)
            with runtime_db.connect_db(db) as connection:
                context = runtime_db.build_digest_render_context(connection)
            self.assertEqual(context["tldr_heading"], "Résumé")
            self.assertEqual(context["digest_sections"][0]["heading"], "Question")

    def test_analysis_package_runs_score_only_without_sibling_skills(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            package = root / "installed-skill"
            shutil.copytree(ROOT / "literature-analysis", package)
            source = root / "paper.md"
            source.write_text("# Argument\nJustice rests on autonomy.\n", encoding="utf-8")
            script = package / "scripts" / "run_analysis.py"

            def run(*args):
                result = subprocess.run([sys.executable, str(script), *args], cwd=root,
                                        capture_output=True, text=True,
                                        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                return json.loads(result.stdout)

            initialized = run("init_runtime", "--source-path", str(source), "--score-only")
            db = initialized["db_path"]
            classification_path = root / "classification.json"
            classification_path.write_text(json.dumps(self.classification()), encoding="utf-8")
            run("persist_literature_classification", "--db-path", db, "--payload-file", str(classification_path))
            prepared = run("persist_literature_score", "--db-path", db)
            draft_path = Path(prepared["scoring_review_draft_path"])
            draft = json.loads(draft_path.read_text(encoding="utf-8"))
            for dimension in draft["dimension_reviews"]:
                dimension.update(confidence=0.7, summary="Assessed from the conceptual argument.")
            for criterion in draft["criterion_reviews"]:
                criterion.update(score=0, reason="The short source does not report enough supporting detail.")
            draft_path.write_text(json.dumps(draft), encoding="utf-8")
            final = run("persist_literature_score", "--db-path", db, "--payload-file", str(draft_path))
            score = json.loads(Path(final["literature_score_path"]).read_text(encoding="utf-8"))
            self.assertEqual(score["schema"], "literature_score.v2")
            self.assertEqual(score["literature_classification"]["profile_id"], "conceptual_normative")
            self.assertEqual(len(score["dimensions"]), 6)
            self.assertEqual(final["digest_path"], "")


if __name__ == "__main__":
    unittest.main()
