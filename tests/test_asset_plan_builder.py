"""
asset_plan_builder 的不联网回归测试。

目标：
1. 显式 asset_plan 会被归一化
2. 没有 asset_plan 时，会从旧 slots 推导兜底
"""

import unittest

from src.asset_plan_builder import ensure_asset_plan


class AssetPlanBuilderTests(unittest.TestCase):
    def test_explicit_asset_plan_is_normalized(self):
        config = {
            "template_id": "TPL_QUIZ_HTML",
            "params": {},
            "slots": {},
            "size_budget": {"tier": "standard_5mb"},
            "asset_plan": {
                "assets": [
                    {
                        "id": "bg_main",
                        "asset_role": "background_main",
                        "type": "2d_image",
                        "asset_source": "generate_2d",
                        "description": "misty oriental background",
                        "usage": "slots.background_image",
                    },
                    {
                        "asset_id": "SFX_FLIP",
                        "asset_role": "sfx_event",
                        "asset_type": "sfx",
                        "source": "preset",
                        "usage": ["slots.sfx[0]"],
                    },
                ]
            },
        }

        normalized, info = ensure_asset_plan(config)

        self.assertEqual(info["coverage_mode"], "llm_declared")
        self.assertEqual(info["asset_count"], 2)
        self.assertEqual(normalized["asset_plan"]["assets"][0]["asset_id"], "bg_main")
        self.assertEqual(normalized["asset_plan"]["assets"][0]["source"], "generate_2d")
        self.assertEqual(
            normalized["asset_plan"]["assets"][0]["usage"],
            ["slots.background_image"],
        )

    def test_slots_are_inferred_when_asset_plan_missing(self):
        config = {
            "template_id": "TPL_TAP",
            "params": {},
            "slots": {
                "background_image": {
                    "description": "golden palace hall",
                    "dimensions": "750x1334",
                },
                "game_objects": [
                    {"id": "obj_01", "description": "jade coin", "dimensions": "120x120"}
                ],
                "ui_elements": [
                    {"id": "ui_01", "description": "combo badge", "dimensions": "200x80"}
                ],
                "sfx": [
                    {"id": "sfx_01", "description": "coin pop", "duration_sec": 0.8}
                ],
                "bgm": {
                    "description": "light oriental pluck",
                    "duration_sec": 30,
                },
            },
            "size_budget": {"tier": "standard_5mb"},
        }

        normalized, info = ensure_asset_plan(config)
        plan = normalized["asset_plan"]

        self.assertEqual(info["coverage_mode"], "inferred_from_slots")
        self.assertEqual(plan["summary"]["total_assets"], 5)
        self.assertEqual(plan["summary"]["source_breakdown"]["generate_2d"], 3)
        self.assertEqual(plan["summary"]["source_breakdown"]["preset"], 2)
        self.assertEqual(plan["assets"][0]["asset_role"], "background_main")

    def test_quiz_template_can_infer_minimal_ui_asset_plan(self):
        config = {
            "template_id": "TPL_QUIZ_HTML",
            "params": {},
            "slots": {
                "title": "你是哪种命格？",
                "questions": [{"text": "Q1", "options": [{"label": "A", "tag": "x"}]}],
                "results": [{"tag": "x", "name": "凤栖梧桐", "description": "..." }],
                "cta": {"text": "查看完整报告", "url": "https://example.com"},
            },
            "size_budget": {"tier": "standard_5mb"},
        }

        normalized, info = ensure_asset_plan(config)
        plan = normalized["asset_plan"]

        self.assertEqual(info["coverage_mode"], "inferred_from_slots")
        self.assertGreaterEqual(plan["summary"]["total_assets"], 4)
        roles = {item["asset_role"] for item in plan["assets"]}
        self.assertIn("background_main", roles)
        self.assertIn("question_card", roles)
        self.assertIn("result_card", roles)
        self.assertIn("cta_button", roles)


if __name__ == "__main__":
    unittest.main()
