"""
TPL_DRAG 的不联网回归测试。

目标：
1. fixtures 路径能独立构建 playable.html
2. 产物中包含拖拽模板的关键文案和结构
"""

import json
import tempfile
import unittest
from pathlib import Path

from src.builders import build_playable


class DragTemplatePipelineTests(unittest.TestCase):
    def test_build_drag_template_with_fixtures(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            config_path = tmp / "playable_config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "template_id": "TPL_DRAG",
                        "params": {
                            "primary_color": "#111827",
                            "accent_color": "#f97316",
                            "surface_style": "soft",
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

            self.assertEqual(result["template_id"], "TPL_DRAG")
            self.assertEqual(result["slots_source"], "fixtures")
            self.assertTrue(result["html_path"].exists())

            html = result["html_path"].read_text(encoding="utf-8")
            self.assertIn("把灵符拖回神龛", html)
            self.assertIn("Drag Items", html)
            self.assertIn("拖动灵符到对应神龛", html)


if __name__ == "__main__":
    unittest.main()
