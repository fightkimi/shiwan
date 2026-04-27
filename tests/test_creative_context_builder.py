"""
creative_context_builder 的不联网回归测试。

目标：
1. human direction 会被正确解析成 bullets
2. local cases 会被筛选并写入 creative_context
3. web_findings 在 Phase 1 保持禁用但结构存在
"""

import unittest

from src.creative_context_builder import build_creative_context


def _brief():
    return {
        "category": "工具",
        "sub_category": "命理玄学测评",
        "target_audience": {
            "age_range": "22-40",
            "gender": "女性为主",
            "tags": ["都市白领", "玄学爱好者", "爱做测试"],
            "market_region": "大中华区",
        },
        "emotion_tone": ["神秘感", "窥探自我", "社交分享欲"],
        "conversion_goal": "下载安装",
        "size_tier": "standard_5mb",
        "style_preference": "东方水墨",
    }


def _cases_library():
    return {
        "cases": [
            {
                "id": "case_017",
                "category": "工具",
                "sub_category": "人格测评",
                "emotion_tone": ["神秘感", "窥探自我"],
                "trend_status": "emerging",
            },
            {
                "id": "case_019",
                "category": "工具",
                "sub_category": "命理测试",
                "emotion_tone": ["神秘感", "社交分享欲"],
                "trend_status": "trending",
            },
            {
                "id": "case_002",
                "category": "休闲",
                "sub_category": "合成消除",
                "emotion_tone": ["治愈", "秩序感"],
                "trend_status": "trending",
            },
        ]
    }


def _assets_context():
    return {
        "enabled": True,
        "source_path": "/tmp/assets_library/example/manifest.yaml",
        "project": "玄机馆 · 命理测评",
        "style_hint": "eastern_mystic",
        "summary": {
            "total_assets": 3,
            "by_type": {"2d_image": 1, "ui_element": 1, "sfx": 1},
            "reusable_asset_ids": ["IMG_BG_FOG", "UI_CARD_RESULT", "SFX_REVEAL"],
        },
        "items": [
            {"id": "IMG_BG_FOG", "type": "2d_image", "description": "soft oriental ink fog background"}
        ],
    }


class CreativeContextBuilderTests(unittest.TestCase):
    def test_build_creative_context_with_human_direction(self):
        context = build_creative_context(
            product_brief=_brief(),
            cases_library=_cases_library(),
            human_direction_text="- 不要做传统算命擦边\n- 至少 1 套方案要有截图分享冲动",
            assets_context=_assets_context(),
        )

        self.assertTrue(context["human_direction"]["enabled"])
        self.assertEqual(
            context["human_direction"]["bullets"],
            ["不要做传统算命擦边", "至少 1 套方案要有截图分享冲动"],
        )
        self.assertFalse(context["web_findings"]["enabled"])
        self.assertEqual(context["web_findings"]["items"], [])
        self.assertTrue(context["assets_library"]["enabled"])
        self.assertIn("IMG_BG_FOG", context["assets_library"]["summary"]["reusable_asset_ids"])
        self.assertTrue(context["local_cases"]["enabled"])
        self.assertGreaterEqual(len(context["local_cases"]["selected_case_ids"]), 1)
        self.assertIn("human_direction", context["fusion_policy"]["priority_order"])
        self.assertIn("assets_library", context["fusion_policy"]["priority_order"])

    def test_build_creative_context_without_human_direction_still_returns_structure(self):
        context = build_creative_context(
            product_brief=_brief(),
            cases_library=_cases_library(),
            human_direction_text=None,
        )

        self.assertFalse(context["human_direction"]["enabled"])
        self.assertEqual(context["human_direction"]["bullets"], [])
        self.assertIn("items", context["local_cases"])
        self.assertGreaterEqual(len(context["local_cases"]["items"]), 1)


if __name__ == "__main__":
    unittest.main()
