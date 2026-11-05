import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO_ROOT / "literature-digest"
RUN_DIGEST = SKILL_DIR / "scripts" / "run_digest.py"
PROFILES_PATH = SKILL_DIR / "assets" / "literature_profiles.json"
PROFILE_IDS = (
    "quantitative_empirical",
    "qualitative_empirical",
    "interpretive_historical",
    "conceptual_normative",
    "formal_theoretical",
    "review_synthesis",
    "mixed_methods",
    "general",
)


def _payload(profile_id="general", confidence="high"):
    return {
        "literature_classification": {
            "disciplines": ["test-field"],
            "profile_id": profile_id,
            "confidence": confidence,
            "reason": "The source's evidence structure matches this profile.",
        },
        "digest_slots": {
            "tldr": {"paragraphs": ["TLDR paragraph"]},
            "focus": {"items": ["focus item"]},
            "basis": {"items": ["basis item"]},
            "analysis": {"items": ["analysis item"]},
            "limits": {"items": ["limits item"]},
        },
        "section_summaries": [
            {"source_heading": "Methods", "items": ["section item"]}
        ],
    }


class DigestProfilesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))[
            "profiles"
        ]

    def run_render(
        self,
        source_path,
        payload,
        language="zh-CN",
        template_path=None,
        script_path=RUN_DIGEST,
    ):
        source_path = Path(source_path)
        payload_path = source_path.parent / "digest_payload.json"
        payload_path.write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )
        command = [
            sys.executable,
            str(script_path),
            "--mode",
            "render",
            "--source-path",
            str(source_path),
            "--language",
            language,
            "--payload-file",
            str(payload_path),
        ]
        if template_path is not None:
            command.extend(["--template-file", str(template_path)])
        return subprocess.run(
            command,
            cwd=source_path.parent,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )

    def run_normalize(self, source_path, script_path=RUN_DIGEST):
        source_path = Path(source_path)
        return subprocess.run(
            [
                sys.executable,
                str(script_path),
                "--mode",
                "normalize",
                "--source-path",
                str(source_path),
            ],
            cwd=source_path.parent,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )

    def assert_ordered(self, text, markers):
        cursor = 0
        for marker in markers:
            position = text.find(marker, cursor)
            self.assertNotEqual(position, -1, f"Missing or out of order: {marker!r}")
            cursor = position + len(marker)

    def assert_render_error_shape(self, result):
        self.assertNotEqual(result.returncode, 0)
        output = json.loads(result.stdout)
        self.assertEqual(
            set(output), {"digest_path", "provenance", "warnings", "error"}
        )
        self.assertEqual(output["digest_path"], "")
        self.assertEqual(
            set(output["provenance"]), {"generated_at", "input_hash"}
        )
        self.assertEqual(output["provenance"]["generated_at"], "")
        self.assertEqual(output["provenance"]["input_hash"], "")
        self.assertIsInstance(output["warnings"], list)
        self.assertEqual(output["error"]["code"], "render_failed")
        self.assertTrue(output["error"]["message"])
        return output

    def profile_markers(self, profile_id, language):
        language_key = "zh-CN" if language.startswith("zh") else "en-US"
        summary_heading = (
            "分章节总结" if language_key == "zh-CN" else "Section-by-Section Summary"
        )
        payload = _payload(profile_id)
        markers = ["## TL;DR", payload["digest_slots"]["tldr"]["paragraphs"][0]]
        for section in self.profiles[profile_id]["digest_sections"]:
            slot_key = section["slot_key"]
            markers.append(f"## {section['heading'][language_key]}")
            markers.append(payload["digest_slots"][slot_key]["items"][0])
        markers.extend(
            [f"## {summary_heading}", "### Methods", "section item"]
        )
        return markers

    def test_eight_profiles_render_registry_headings_and_order_in_chinese_and_english(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for profile_id in PROFILE_IDS:
                for language in ("zh-CN", "en-US"):
                    with self.subTest(profile_id=profile_id, language=language):
                        case_dir = root / f"{profile_id}-{language}"
                        case_dir.mkdir()
                        source_path = case_dir / "paper.md"
                        source_path.write_text(
                            "# Title\n\n## Methods\n\nMethod text.\n",
                            encoding="utf-8",
                        )
                        result = self.run_render(
                            source_path, _payload(profile_id), language
                        )
                        self.assertEqual(
                            result.returncode,
                            0,
                            result.stderr + result.stdout,
                        )
                        output = json.loads(result.stdout)
                        self.assertEqual(
                            set(output),
                            {"digest_path", "provenance", "warnings", "error"},
                        )
                        self.assertEqual(
                            set(output["provenance"]),
                            {"generated_at", "input_hash"},
                        )
                        self.assertIsNone(output["error"])
                        self.assertEqual(output["warnings"], [])
                        self.assertEqual(
                            output["digest_path"], str((case_dir / "digest.md").resolve())
                        )
                        expected_hash = hashlib.sha256(
                            source_path.read_bytes()
                        ).hexdigest()
                        self.assertEqual(
                            output["provenance"]["input_hash"],
                            f"sha256:{expected_hash}",
                        )
                        rendered = Path(output["digest_path"]).read_text(
                            encoding="utf-8"
                        )
                        self.assertEqual(
                            sorted(path.name for path in case_dir.iterdir()),
                            ["digest.md", "digest_payload.json", "paper.md"],
                        )
                        self.assert_ordered(
                            rendered, self.profile_markers(profile_id, language)
                        )

    def test_low_confidence_uses_general_profile_and_warns(self):
        with tempfile.TemporaryDirectory() as td:
            source_path = Path(td) / "paper.md"
            source_path.write_text("# Title\n", encoding="utf-8")
            payload = _payload("formal_theoretical", " LOW ")
            payload["literature_classification"]["profile_id"] = (
                " formal_theoretical "
            )

            result = self.run_render(source_path, payload)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            output = json.loads(result.stdout)
            self.assertEqual(output["warnings"], ["classification_low_confidence"])
            rendered = Path(output["digest_path"]).read_text(encoding="utf-8")
            self.assert_ordered(rendered, self.profile_markers("general", "zh-CN"))

    def test_invalid_classification_and_payload_keep_stable_error_shape(self):
        cases = {}
        missing_classification = _payload()
        missing_classification.pop("literature_classification")
        cases["missing_classification"] = missing_classification

        unknown_profile = _payload()
        unknown_profile["literature_classification"]["profile_id"] = "unknown"
        cases["unknown_profile"] = unknown_profile

        invalid_confidence = _payload()
        invalid_confidence["literature_classification"]["confidence"] = "certain"
        cases["invalid_confidence"] = invalid_confidence

        missing_reason = _payload()
        missing_reason["literature_classification"]["reason"] = " "
        cases["missing_reason"] = missing_reason

        old_slots = _payload()
        old_slots["digest_slots"] = {
            "tldr": {"paragraphs": ["summary"]},
            "research_question_and_contributions": {
                "research_question": "question",
                "contributions": ["contribution"],
            },
            "method_highlights": {"items": ["method"]},
            "key_results": {"items": ["result"]},
            "limitations_and_reproducibility": {"items": ["limit"]},
        }
        cases["old_slots"] = old_slots

        empty_focus = _payload()
        empty_focus["digest_slots"]["focus"]["items"] = []
        cases["empty_focus"] = empty_focus

        blank_section = _payload()
        blank_section["section_summaries"][0]["items"] = [" "]
        cases["blank_section"] = blank_section

        with tempfile.TemporaryDirectory() as td:
            source_path = Path(td) / "paper.md"
            source_path.write_text("# Title\n", encoding="utf-8")
            for name, payload in cases.items():
                with self.subTest(name=name):
                    self.assert_render_error_shape(
                        self.run_render(source_path, copy.deepcopy(payload))
                    )

            invalid_json = Path(td) / "invalid.json"
            invalid_json.write_text("{not-json", encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(RUN_DIGEST),
                    "--mode",
                    "render",
                    "--source-path",
                    str(source_path),
                    "--payload-file",
                    str(invalid_json),
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            )
            self.assert_render_error_shape(result)

    def test_template_override_receives_registry_context(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source_path = root / "paper.md"
            source_path.write_text("# Title\n", encoding="utf-8")
            template_path = root / "override.j2"
            template_path.write_text(
                "LANG={{ language }}\n"
                "TLDR={{ tldr_heading }}\n"
                "{% for section in digest_sections %}"
                "SECTION={{ section.heading }}|{{ section['items'][0] }}\n"
                "{% endfor %}"
                "SUMMARIES={{ section_summaries_heading }}\n",
                encoding="utf-8",
            )
            payload = _payload("review_synthesis")

            result = self.run_render(
                source_path,
                payload,
                template_path=template_path,
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            output = json.loads(result.stdout)
            rendered = Path(output["digest_path"]).read_text(encoding="utf-8")
            self.assertIn("LANG=zh-CN", rendered)
            self.assertIn("TLDR=TL;DR", rendered)
            self.assertIn("SUMMARIES=分章节总结", rendered)
            markers = []
            for section in self.profiles["review_synthesis"]["digest_sections"]:
                slot_key = section["slot_key"]
                markers.append(f"SECTION={section['heading']['zh-CN']}|")
                markers.append(payload["digest_slots"][slot_key]["items"][0])
            self.assert_ordered(rendered, markers)
            self.assertNotIn("## TL;DR", rendered)

    def test_non_zh_en_language_requires_all_six_heading_translations(self):
        translations = {
            "tldr": "Résumé",
            "focus": "Question et apport",
            "basis": "Fondement",
            "analysis": "Analyse",
            "limits": "Limites",
            "section_summaries": "Résumé par section",
        }
        with tempfile.TemporaryDirectory() as td:
            source_path = Path(td) / "paper.md"
            source_path.write_text("# Title\n", encoding="utf-8")

            missing = _payload("mixed_methods")
            self.assert_render_error_shape(
                self.run_render(source_path, missing, language="fr-FR")
            )

            partial = _payload("mixed_methods")
            partial["heading_translations"] = {
                key: value
                for key, value in translations.items()
                if key != "limits"
            }
            output = self.assert_render_error_shape(
                self.run_render(source_path, partial, language="fr-FR")
            )
            self.assertIn("limits", output["error"]["message"])

            complete = _payload("mixed_methods")
            complete["heading_translations"] = translations
            result = self.run_render(source_path, complete, language="fr-FR")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            rendered = Path(json.loads(result.stdout)["digest_path"]).read_text(
                encoding="utf-8"
            )
            markers = [
                f"## {translations['tldr']}",
                "TLDR paragraph",
                f"## {translations['focus']}",
                "focus item",
                f"## {translations['basis']}",
                "basis item",
                f"## {translations['analysis']}",
                "analysis item",
                f"## {translations['limits']}",
                "limits item",
                f"## {translations['section_summaries']}",
                "### Methods",
                "section item",
            ]
            self.assert_ordered(rendered, markers)

    def test_standalone_copied_skill_runs_without_repository_siblings(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            copied_skill = root / "standalone" / "literature-digest"
            shutil.copytree(SKILL_DIR, copied_skill)
            source_path = root / "inputs" / "paper.md"
            source_path.parent.mkdir()
            source_path.write_text("# Title\n\n## Results\n", encoding="utf-8")
            script_path = copied_skill / "scripts" / "run_digest.py"

            result = self.run_render(
                source_path,
                _payload("quantitative_empirical"),
                script_path=script_path,
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            output = json.loads(result.stdout)
            self.assertIsNone(output["error"])
            self.assertTrue(Path(output["digest_path"]).is_file())

    def test_latex_directory_renders_and_hashes_normalized_text(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project_dir = root / "paper-project"
            project_dir.mkdir()
            (project_dir / "main.tex").write_text(
                "\\documentclass{article}\n"
                "\\begin{document}\n"
                "Directory text.\n"
                "\\end{document}\n",
                encoding="utf-8",
            )

            normalize_result = self.run_normalize(project_dir)
            self.assertEqual(
                normalize_result.returncode, 0, normalize_result.stderr
            )
            normalized = json.loads(normalize_result.stdout)
            render_result = self.run_render(project_dir, _payload())
            self.assertEqual(render_result.returncode, 0, render_result.stderr)
            output = json.loads(render_result.stdout)
            self.assertEqual(
                output["provenance"]["input_hash"], normalized["input_hash"]
            )
            self.assertEqual(
                output["digest_path"], str((root / "digest.md").resolve())
            )


if __name__ == "__main__":
    unittest.main()
