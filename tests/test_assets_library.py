"""
assets_library 的不联网回归测试。

目标：
1. 相对路径能正确解析
2. manifest 能被构建成 assets_context
"""

import tempfile
import unittest
from pathlib import Path

from src.assets_library import load_assets_context, resolve_assets_library_path


class AssetsLibraryTests(unittest.TestCase):
    def test_resolve_relative_assets_library_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir) / "inputs"
            base.mkdir(parents=True, exist_ok=True)
            target = resolve_assets_library_path("../assets_library/demo/manifest.yaml", base)
            self.assertTrue(str(target).endswith("/assets_library/demo/manifest.yaml"))

    def test_load_assets_context_from_manifest(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            manifest = root / "assets_library" / "demo" / "manifest.yaml"
            manifest.parent.mkdir(parents=True, exist_ok=True)
            manifest.write_text(
                """
manifest_version: "1.0"
project: "Demo Quiz"
style_hint: "eastern_mystic"
assets:
  - id: IMG_BG
    type: 2d_image
    description: "misty background"
    size_kb: 120
    rights: "company_owned"
    tags: [mystic]
  - id: SFX_REVEAL
    type: sfx
    description: "reveal chime"
    rights: "company_owned"
""".strip(),
                encoding="utf-8",
            )

            context = load_assets_context(str(manifest), base_dir=root)

            self.assertTrue(context["enabled"])
            self.assertEqual(context["project"], "Demo Quiz")
            self.assertEqual(context["style_hint"], "eastern_mystic")
            self.assertEqual(context["summary"]["total_assets"], 2)
            self.assertIn("IMG_BG", context["summary"]["reusable_asset_ids"])


if __name__ == "__main__":
    unittest.main()
