import importlib.util
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
CATALOGUE_PATH = REPO_ROOT / "literature-analysis" / "assets" / "literature_profiles.json"
PROJECTION_PATH = REPO_ROOT / "literature-digest" / "assets" / "literature_profiles.json"
SYNC_PATH = REPO_ROOT / "scripts" / "sync_literature_profiles.py"


def load_sync_module():
    spec = importlib.util.spec_from_file_location("sync_literature_profiles", SYNC_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LiteratureProfilesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        cls.sync = load_sync_module()

    def test_catalogue_has_eight_profiles_with_ordered_multilingual_sections(self):
        expected = {
            "quantitative_empirical": (
                "量化实证",
                ["研究问题与贡献", "方法要点", "关键结果", "局限与可复现性线索"],
            ),
            "qualitative_empirical": (
                "质性实证",
                ["研究问题与语境", "材料与研究过程", "主题发现与解释", "反思与适用边界"],
            ),
            "interpretive_historical": (
                "历史／文本阐释",
                ["问题意识与核心论点", "史料文本与语境", "阐释路径与论证", "争议与解释边界"],
            ),
            "conceptual_normative": (
                "概念／规范论证",
                ["问题与核心立场", "概念前提与理论框架", "论证链与异议回应", "适用边界与未决问题"],
            ),
            "formal_theoretical": (
                "形式理论",
                ["理论问题与贡献", "定义假设与形式框架", "主要命题与证明思路", "成立条件与理论边界"],
            ),
            "review_synthesis": (
                "综述综合",
                ["综述问题与范围", "文献选择与综合方式", "研究脉络、共识与分歧", "证据缺口与综述局限"],
            ),
            "mixed_methods": (
                "混合方法",
                ["研究问题与整合设计", "数据材料与双轨方法", "联合发现与整合解释", "分歧、局限与适用边界"],
            ),
            "general": (
                "通用",
                ["主题问题与核心主张", "材料依据与分析路径", "主要论证与结论", "局限与未决问题"],
            ),
        }

        self.assertEqual(self.catalogue["schema"], "literature_profiles.v1")
        self.assertEqual(set(self.catalogue["profiles"]), set(expected))
        for profile_id, (zh_name, zh_headings) in expected.items():
            with self.subTest(profile_id=profile_id):
                profile = self.catalogue["profiles"][profile_id]
                self.assertEqual(profile["profile_id"], profile_id)
                self.assertEqual(profile["name"]["zh-CN"], zh_name)
                self.assertTrue(profile["name"]["en-US"].strip())
                self.assertTrue(profile["description"].strip())
                self.assertEqual(profile["rubric_id"], f"literature-score.{profile_id}.v1")
                self.assertEqual(
                    [section["slot_key"] for section in profile["digest_sections"]],
                    ["focus", "basis", "analysis", "limits"],
                )
                self.assertEqual(
                    [section["heading"]["zh-CN"] for section in profile["digest_sections"]],
                    zh_headings,
                )
                for section in profile["digest_sections"]:
                    self.assertTrue(section["heading"]["en-US"].strip())
                    self.assertTrue(section["prompt"].strip())

    def test_dimensions_and_criteria_are_complete_unique_and_bounded(self):
        dimensions = self.catalogue["dimensions"]
        legacy_keys = {
            "methodological_rigor",
            "evidence_completeness",
            "reproducibility",
            "innovation_signals",
            "research_impact_potential",
            "writing_quality",
        }
        criterion_keys = []
        for dimension_key, dimension in dimensions.items():
            with self.subTest(dimension_key=dimension_key):
                self.assertEqual(dimension["dimension_key"], dimension_key)
                self.assertTrue(dimension["name"].strip())
                self.assertTrue(dimension["prompt"].strip())
                self.assertTrue(dimension["criteria"])
                if dimension_key not in legacy_keys:
                    self.assertTrue(all(criterion["max_score"] == 5 for criterion in dimension["criteria"]))
            for criterion in dimension["criteria"]:
                criterion_keys.append(criterion["criterion_key"])
                self.assertIs(type(criterion["max_score"]), int)
                self.assertGreaterEqual(criterion["max_score"], 1)
                self.assertLessEqual(criterion["max_score"], 5)
                self.assertTrue(criterion["name"].strip())
                self.assertTrue(criterion["prompt"].strip())
        self.assertEqual(len(criterion_keys), len(set(criterion_keys)))

    def test_profile_dimension_references_are_complete_and_sum_to_one(self):
        dimensions = self.catalogue["dimensions"]
        all_referenced_keys = set()
        for profile_id, profile in self.catalogue["profiles"].items():
            with self.subTest(profile_id=profile_id):
                references = profile["dimensions"]
                referenced_keys = [reference["dimension_key"] for reference in references]
                all_referenced_keys.update(referenced_keys)
                self.assertEqual(len(referenced_keys), len(set(referenced_keys)))
                self.assertEqual(len(referenced_keys), 6)
                self.assertEqual([reference["weight"] for reference in references], [0.25, 0.20, 0.15, 0.15, 0.15, 0.10])
                self.assertTrue(set(referenced_keys).issubset(dimensions))
                self.assertAlmostEqual(
                    sum(reference["weight"] for reference in references), 1.0, places=12
                )
                self.assertEqual(referenced_keys[-1], "writing_quality")
                self.assertEqual(references[-1]["weight"], 0.10)
        self.assertEqual(all_referenced_keys, set(dimensions))

    def test_quantitative_profile_matches_explicit_legacy_contract(self):
        expected_dimensions = [
            ("methodological_rigor", 0.25),
            ("evidence_completeness", 0.20),
            ("reproducibility", 0.15),
            ("innovation_signals", 0.15),
            ("research_impact_potential", 0.15),
            ("writing_quality", 0.10),
        ]
        actual = self.catalogue["profiles"]["quantitative_empirical"]["dimensions"]
        self.assertEqual(
            [(reference["dimension_key"], reference["weight"]) for reference in actual],
            expected_dimensions,
        )

        criterion = self.catalogue["dimensions"]["methodological_rigor"]["criteria"][0]
        self.assertEqual(
            criterion,
            {
                "criterion_key": "research_question_clarity",
                "name": "Research Question Clarity",
                "max_score": 5,
                "prompt": "论文是否清楚说明研究目标、问题或假设？",
            },
        )
        self.assertEqual(
            self.catalogue["dimensions"]["reproducibility"]["criteria"][0]["max_score"],
            3,
        )

    def test_writing_quality_is_defined_once_and_reused_by_every_profile(self):
        writing_quality = self.catalogue["dimensions"]["writing_quality"]
        self.assertEqual(writing_quality["name"], "Writing Quality")
        self.assertEqual(len(writing_quality["criteria"]), 5)
        for profile in self.catalogue["profiles"].values():
            writing_references = [
                reference
                for reference in profile["dimensions"]
                if reference["dimension_key"] == "writing_quality"
            ]
            self.assertEqual(writing_references, [{"dimension_key": "writing_quality", "weight": 0.10}])

    def test_projection_contains_only_digest_contract_data(self):
        projection = self.sync.build_projection(self.catalogue)
        self.assertEqual(set(projection), {"schema", "profiles"})
        self.assertEqual(projection["schema"], self.catalogue["schema"])
        self.assertEqual(set(projection["profiles"]), set(self.catalogue["profiles"]))
        for profile_id, profile in projection["profiles"].items():
            with self.subTest(profile_id=profile_id):
                expected_fields = {
                    "profile_id",
                    "name",
                    "description",
                    "digest_sections",
                }
                self.assertEqual(
                    set(profile),
                    expected_fields,
                )
                self.assertEqual(
                    profile,
                    {
                        key: value
                        for key, value in self.catalogue["profiles"][profile_id].items()
                        if key in expected_fields
                    },
                )

    def test_sync_check_uses_semantic_equality_and_detects_drift_without_writing(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            canonical_path = root / "canonical.json"
            projection_path = root / "nested" / "projection.json"
            canonical_path.write_text(
                json.dumps(self.catalogue, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            self.sync.write_projection(canonical_path, projection_path)
            self.assertTrue(self.sync.check_projection(canonical_path, projection_path))

            drifted = deepcopy(self.sync.read_json(projection_path))
            drifted["profiles"]["general"]["digest_sections"][0]["heading"]["zh-CN"] += "（漂移）"
            projection_path.write_text(
                json.dumps(drifted, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            before_check = projection_path.read_bytes()
            self.assertFalse(self.sync.check_projection(canonical_path, projection_path))
            self.assertEqual(projection_path.read_bytes(), before_check)


if __name__ == "__main__":
    unittest.main()
