"""
素材生成任务清单的不联网回归测试。

目标：
1. pending_generate_2d 会进入 generation_tasks.json
2. 任务中携带 style_hint / brand_colors / size_tier
"""

import json
import tempfile
import unittest
from pathlib import Path

from src.assets_pipeline import prepare_assets
from src.utils import dump_yaml


class AssetsGenerationQueueTests(unittest.TestCase):
    def test_generation_tasks_include_context_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            config_path = root / "playable_config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "template_id": "TPL_QUIZ_HTML",
                        "params": {},
                        "slots": {},
                        "size_budget": {"tier": "standard_5mb"},
                        "asset_plan": {
                            "assets": [
                                {
                                    "asset_id": "QUIZ_CARD",
                                    "asset_role": "question_card",
                                    "asset_type": "ui_element",
                                    "source": "generate_2d",
                                    "description": "ornate question card ui",
                                }
                            ]
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            assets_context_path = root / "assets_context.yaml"
            dump_yaml(
                {
                    "enabled": True,
                    "source_path": "/tmp/fake-manifest.yaml",
                    "project": "Demo Quiz",
                    "style_hint": "eastern_mystic",
                    "summary": {
                        "total_assets": 0,
                        "by_type": {},
                        "reusable_asset_ids": [],
                    },
                    "items": [],
                },
                assets_context_path,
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

            result = prepare_assets(
                str(config_path),
                assets_context_path=str(assets_context_path),
                input_snapshot_path=str(input_snapshot_path),
                output_dir=str(root / "assets"),
            )

            queue = json.loads(result["generation_tasks_path"].read_text(encoding="utf-8"))
            self.assertEqual(queue["summary"]["total_tasks"], 1)
            task = queue["tasks"][0]
            self.assertEqual(task["asset_id"], "QUIZ_CARD")
            self.assertEqual(task["kind"], "generate_2d")
            self.assertEqual(task["style_hint"], "eastern_mystic")
            self.assertEqual(task["brand_colors"], ["#4A148C", "#F5F0E8"])
            self.assertEqual(task["size_tier"], "standard_5mb")
            self.assertIn("ornate question card ui", task["prompt_text"])


if __name__ == "__main__":
    unittest.main()
