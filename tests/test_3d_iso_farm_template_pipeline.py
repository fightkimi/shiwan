"""
TPL_3D_ISO_FARM 的不联网回归测试。

目标：
1. fixtures 路径能独立构建 playable.html
2. 产物中包含等距农场模板关键结构
3. asset_plan 能为 3D 场景推导 3d_model 资产契约
"""

import json
import tempfile
import unittest
from pathlib import Path

from src.asset_plan_builder import ensure_asset_plan
from src.builders import build_playable
from src.builders.slot_filler import SlotFillError, _validate_slots


class IsoFarm3DTemplatePipelineTests(unittest.TestCase):
    def test_build_3d_iso_farm_template_with_fixtures(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            config_path = tmp / "playable_config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "template_id": "TPL_3D_ISO_FARM",
                        "params": {
                            "primary_color": "#ff6b2c",
                            "grass_color": "#75bf32",
                            "dirt_color": "#d89a42",
                            "machine_color": "#ef4d35",
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = build_playable(
                config_path=str(config_path),
                use_fixtures=True,
                output_dir=str(tmp),
            )

            self.assertEqual(result["template_id"], "TPL_3D_ISO_FARM")
            self.assertEqual(result["slots_source"], "fixtures")
            self.assertTrue(result["html_path"].exists())

            html = result["html_path"].read_text(encoding="utf-8")
            self.assertIn("把小鸡赶回农场", html)
            self.assertIn("scene", html)
            self.assertIn("machine", html)
            self.assertIn("animal", html)
            self.assertIn("INSTALL", html)

    def test_validate_3d_iso_farm_slots_rejects_too_few_actors(self):
        with self.assertRaises(SlotFillError):
            _validate_slots(
                "TPL_3D_ISO_FARM",
                {
                    "title": "demo",
                    "subtitle": "demo",
                    "instruction_text": "demo",
                    "score_label": "收集",
                    "collect_goal": 1,
                    "scene": {"theme": "农场"},
                    "actors": [{"id": "A", "label": "鸡", "type": "chicken"}],
                    "success_state": {"title": "done"},
                    "cta": {"text": "安装", "url": "#"},
                },
            )

    def test_3d_iso_farm_asset_plan_infers_3d_models(self):
        config = {
            "template_id": "TPL_3D_ISO_FARM",
            "slots": {
                "scene": {
                    "ground_label": "绿地牧场",
                    "machine_label": "饲料机器",
                    "player_label": "农场主",
                },
                "actors": [{"id": "CHICK_01", "label": "小鸡", "type": "chicken"}],
                "cta": {"text": "安装继续经营"},
            },
        }

        normalized, info = ensure_asset_plan(config)

        self.assertGreaterEqual(info["asset_count"], 5)
        assets = normalized["asset_plan"]["assets"]
        roles = {item["asset_role"] for item in assets}
        types = {item["asset_type"] for item in assets}
        self.assertIn("animal_actor", roles)
        self.assertIn("machine_prop", roles)
        self.assertIn("3d_model", types)


if __name__ == "__main__":
    unittest.main()
