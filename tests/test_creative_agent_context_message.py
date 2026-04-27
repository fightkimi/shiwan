"""
creative_agent 在 Phase 1 下的上下文输入回归测试。

目标：
1. creative_context 存在时，user message 中包含 human_direction / assets_library / local_cases / 优先级说明
2. 不影响老的内部校验测试
"""

import unittest

from src.creative_agent import _build_user_message_from_context


class CreativeAgentContextMessageTests(unittest.TestCase):
    def test_user_message_from_context_contains_priority_and_human_direction(self):
        product_brief = {
            "category": "工具",
            "sub_category": "命理玄学测评",
            "core_gameplay_tags": ["每日抽签"],
            "references": ["MBTI 性格测试"],
            "emotion_tone": ["神秘感"],
        }
        creative_context = {
            "assets_library": {
                "enabled": True,
                "summary": {
                    "reusable_asset_ids": ["IMG_BG_FOG"],
                },
                "items": [{"id": "IMG_BG_FOG", "type": "2d_image"}],
            },
            "human_direction": {
                "enabled": True,
                "bullets": ["不要做传统算命擦边", "至少 1 套方案要有截图分享冲动"],
            },
            "web_findings": {
                "enabled": False,
                "query": None,
                "items": [],
            },
            "local_cases": {
                "enabled": True,
                "selected_case_ids": ["case_017"],
                "items": [{"id": "case_017", "playstyle": "3 道题出人格结果"}],
            },
            "fusion_policy": {
                "priority_order": ["human_direction", "assets_library", "web_findings", "local_cases"],
                "notes": ["人工方向是硬约束"],
            },
        }

        message = _build_user_message_from_context(product_brief, creative_context)

        self.assertIn("human_direction > assets_library > web_findings > local_cases", message)
        self.assertIn("不要做传统算命擦边", message)
        self.assertIn("IMG_BG_FOG", message)
        self.assertIn("case_017", message)
        self.assertIn("creative_context", message)


if __name__ == "__main__":
    unittest.main()
