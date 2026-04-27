"""
spec_agent 的资产库上下文消息组装测试。
"""

import unittest

from src.spec_agent import _build_user_message


class SpecAgentAssetContextTests(unittest.TestCase):
    def test_user_message_contains_assets_context(self):
        product_brief = {
            "game_name": "玄机馆",
            "category": "工具",
            "sub_category": "命理玄学测评",
        }
        selected_proposal = {
            "proposal_id": "P001",
            "title": "命格测试",
        }
        assets_context = {
            "enabled": True,
            "project": "玄机馆 · 命理测评",
            "style_hint": "eastern_mystic",
            "summary": {
                "total_assets": 2,
                "reusable_asset_ids": ["IMG_BG_FOG", "UI_CARD_RESULT"],
                "by_type": {"2d_image": 1, "ui_element": 1},
            },
            "items": [
                {
                    "id": "IMG_BG_FOG",
                    "type": "2d_image",
                    "description": "soft oriental ink fog background",
                }
            ],
        }

        message = _build_user_message(
            product_brief,
            selected_proposal,
            assets_context=assets_context,
        )

        self.assertIn("assets_context", message)
        self.assertIn("eastern_mystic", message)
        self.assertIn("IMG_BG_FOG", message)
        self.assertIn("asset_ref", message)


if __name__ == "__main__":
    unittest.main()
