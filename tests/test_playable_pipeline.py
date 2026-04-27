"""
一键 playable 构建主管线的不联网回归测试。
"""

import json
import tempfile
import unittest
from pathlib import Path

from src.playable_pipeline import build_full_playable
from src.utils import dump_yaml


class PlayablePipelineTests(unittest.TestCase):
    def test_full_playable_build_generates_assets_and_html(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            config_path = root / "playable_config.json"
            output_dir = root / "dist"
            config_path.write_text(
                json.dumps(
                    {
                        "template_id": "TPL_QUIZ_HTML",
                        "params": {"background_style": "mystical"},
                        "slots": {},
                        "size_budget": {"tier": "standard_5mb"},
                        "asset_plan": {
                            "assets": [
                                {
                                    "asset_id": "QUIZ_BG_MAIN",
                                    "asset_role": "background_main",
                                    "asset_type": "2d_image",
                                    "source": "generate_2d",
                                    "description": "mystic quiz background",
                                },
                                {
                                    "asset_id": "QUIZ_CARD_QUESTION",
                                    "asset_role": "question_card",
                                    "asset_type": "ui_element",
                                    "source": "generate_2d",
                                    "description": "question card frame",
                                },
                            ]
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            input_snapshot_path = root / "input_snapshot.yaml"
            dump_yaml(
                {
                    "style_preference": "东方水墨",
                    "brand_colors": ["#4A148C", "#F5F0E8"],
                    "size_tier": "standard_5mb",
                },
                input_snapshot_path,
            )

            result = build_full_playable(
                str(config_path),
                output_dir=str(output_dir),
                input_snapshot_path=str(input_snapshot_path),
                use_fixtures=True,
            )

            self.assertTrue((output_dir / "assets" / "manifest.json").exists())
            self.assertTrue((output_dir / "assets" / "generation_results.json").exists())
            self.assertTrue((output_dir / "assets" / "images" / "quiz_bg_main.svg").exists())
            self.assertTrue((output_dir / "playable.html").exists())

            html = (output_dir / "playable.html").read_text(encoding="utf-8")
            self.assertIn("data:image/svg+xml;base64,", html)
            self.assertEqual(result["generation"]["summary"]["generated_placeholder_2d"], 2)
            self.assertEqual(result["build"]["assets_summary"]["embedded_assets"], 2)
            self.assertEqual(
                result["final_assets_summary"]["status_counts"]["generated_placeholder_2d"],
                2,
            )


if __name__ == "__main__":
    unittest.main()
