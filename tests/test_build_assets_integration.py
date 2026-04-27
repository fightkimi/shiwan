"""
代码生成阶段读取 assets/manifest.json 的不联网回归测试。
"""

import json
import tempfile
import unittest
from pathlib import Path

from src.builders import build_playable


class BuildAssetsIntegrationTests(unittest.TestCase):
    def test_build_auto_discovers_assets_manifest_and_embeds_image(self):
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
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            assets_dir = root / "assets"
            (assets_dir / "images").mkdir(parents=True, exist_ok=True)
            (assets_dir / "images" / "bg.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"><rect width="10" height="10"/></svg>',
                encoding="utf-8",
            )
            (assets_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "version": "1.0",
                        "assets": [
                            {
                                "asset_id": "QUIZ_BG_MAIN",
                                "asset_role": "background_main",
                                "asset_type": "2d_image",
                                "source": "generate_2d",
                                "status": "generated_placeholder_2d",
                                "output_file": "images/bg.svg",
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = build_playable(str(config_path), use_fixtures=True)

            html = result["html_path"].read_text(encoding="utf-8")
            self.assertIn("data:image/svg+xml;base64,", html)
            self.assertEqual(result["assets_summary"]["embedded_assets"], 1)


if __name__ == "__main__":
    unittest.main()
