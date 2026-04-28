"""
素材阶段主管线的不联网回归测试。

目标：
1. reuse 且文件存在时会真实复制
2. preset 且命中预置素材库时会真实复制
3. generate_2d 会进入 pending 状态
"""

import json
import tempfile
import unittest
from pathlib import Path

from src.assets_pipeline import prepare_assets
from src.utils import dump_yaml


class AssetsPipelineTests(unittest.TestCase):
    def test_prepare_assets_copies_reuse_and_resolves_preset(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            # 1. 造一个真实存在的 assets_library 文件
            lib_dir = root / "assets_library" / "demo"
            image_dir = lib_dir / "images"
            image_dir.mkdir(parents=True, exist_ok=True)
            source_file = image_dir / "bg_fog.png"
            source_file.write_bytes(b"fake-png")

            manifest_path = lib_dir / "manifest.yaml"
            manifest_path.write_text(
                """
manifest_version: "1.0"
project: "Demo Quiz"
style_hint: "eastern_mystic"
assets:
  - id: IMG_BG_FOG
    type: 2d_image
    file: images/bg_fog.png
    description: "soft oriental ink fog background"
""".strip(),
                encoding="utf-8",
            )

            presets_dir = root / "presets"
            (presets_dir / "audio").mkdir(parents=True, exist_ok=True)
            preset_file = presets_dir / "audio" / "confirm.mp3"
            preset_file.write_bytes(b"fake-mp3")
            presets_manifest_path = presets_dir / "manifest.yaml"
            presets_manifest_path.write_text(
                """
manifest_version: "1.0"
assets:
  - id: SFX_UI_CONFIRM
    type: sfx
    file: audio/confirm.mp3
    description: "ui confirm"
""".strip(),
                encoding="utf-8",
            )

            # 2. 写 assets_context.yaml
            assets_context_path = root / "assets_context.yaml"
            dump_yaml(
                {
                    "enabled": True,
                    "source_path": str(manifest_path),
                    "project": "Demo Quiz",
                    "style_hint": "eastern_mystic",
                    "summary": {
                        "total_assets": 1,
                        "by_type": {"2d_image": 1},
                        "reusable_asset_ids": ["IMG_BG_FOG"],
                    },
                    "items": [
                        {"id": "IMG_BG_FOG", "type": "2d_image", "description": "soft oriental ink fog background"}
                    ],
                },
                assets_context_path,
            )

            # 3. 写 playable_config.json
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
                                    "asset_id": "BG_MAIN",
                                    "asset_role": "background_main",
                                    "asset_type": "2d_image",
                                    "source": "reuse",
                                    "asset_ref": "IMG_BG_FOG",
                                    "description": "reuse bg",
                                },
                                {
                                    "asset_id": "QUIZ_CARD",
                                    "asset_role": "question_card",
                                    "asset_type": "ui_element",
                                    "source": "generate_2d",
                                    "description": "question card ui",
                                },
                                {
                                    "asset_id": "BGM_MAIN",
                                    "asset_role": "sfx_event",
                                    "asset_type": "sfx",
                                    "source": "preset",
                                    "asset_ref": "SFX_UI_CONFIRM",
                                    "description": "confirm sfx",
                                },
                            ]
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = prepare_assets(
                str(config_path),
                assets_context_path=str(assets_context_path),
                presets_manifest_path=str(presets_manifest_path),
                output_dir=str(root / "assets"),
            )

            self.assertTrue(result["manifest_path"].exists())
            self.assertTrue(result["report_path"].exists())

            copied = root / "assets" / "images" / "bg_fog.png"
            self.assertTrue(copied.exists())
            preset_copied = root / "assets" / "audio" / "confirm.mp3"
            self.assertTrue(preset_copied.exists())

            manifest = json.loads(result["manifest_path"].read_text(encoding="utf-8"))
            statuses = {item["asset_id"]: item["status"] for item in manifest["assets"]}
            self.assertEqual(statuses["BG_MAIN"], "resolved_reuse")
            self.assertEqual(statuses["QUIZ_CARD"], "pending_generate_2d")
            self.assertEqual(statuses["BGM_MAIN"], "resolved_preset")

    def test_prepare_assets_auto_matches_preset_when_ref_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            presets_dir = root / "presets"
            (presets_dir / "audio").mkdir(parents=True, exist_ok=True)
            preset_file = presets_dir / "audio" / "drag_confirm.mp3"
            preset_file.write_bytes(b"fake-drag-mp3")
            presets_manifest_path = presets_dir / "manifest.yaml"
            presets_manifest_path.write_text(
                """
manifest_version: "1.0"
assets:
  - id: SFX_DRAG_CONFIRM
    type: sfx
    file: audio/drag_confirm.mp3
    description: "drag drop ui confirm sound"
    tags: [drag, drop, ui, confirm]
""".strip(),
                encoding="utf-8",
            )
            config_path = root / "playable_config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "template_id": "TPL_DRAG",
                        "params": {},
                        "slots": {},
                        "asset_plan": {
                            "assets": [
                                {
                                    "asset_id": "SFX_DRAG",
                                    "asset_role": "sfx_event",
                                    "asset_type": "sfx",
                                    "source": "preset",
                                    "asset_ref": None,
                                    "description": "soft drag drop confirm sound",
                                }
                            ]
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = prepare_assets(
                str(config_path),
                presets_manifest_path=str(presets_manifest_path),
                output_dir=str(root / "assets"),
            )

            manifest = json.loads(result["manifest_path"].read_text(encoding="utf-8"))
            item = manifest["assets"][0]
            self.assertEqual(item["status"], "resolved_preset")
            self.assertEqual(item["asset_ref"], "SFX_DRAG_CONFIRM")
            self.assertTrue((root / "assets" / "audio" / "drag_confirm.mp3").exists())

    def test_prepare_assets_auto_matches_preset_when_ref_invalid(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            presets_dir = root / "presets"
            (presets_dir / "audio").mkdir(parents=True, exist_ok=True)
            preset_file = presets_dir / "audio" / "confirm.mp3"
            preset_file.write_bytes(b"fake-confirm-mp3")
            presets_manifest_path = presets_dir / "manifest.yaml"
            presets_manifest_path.write_text(
                """
manifest_version: "1.0"
assets:
  - id: SFX_UI_CONFIRM
    type: sfx
    file: audio/confirm.mp3
    description: "ui confirm click sound"
    tags: [ui, click, confirm]
""".strip(),
                encoding="utf-8",
            )
            config_path = root / "playable_config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "template_id": "TPL_DRAG",
                        "asset_plan": {
                            "assets": [
                                {
                                    "asset_id": "SFX_DRAG",
                                    "asset_role": "sfx_event",
                                    "asset_type": "sfx",
                                    "source": "preset",
                                    "asset_ref": "SFX_02",
                                    "description": "ui confirm sound after drag placement",
                                }
                            ]
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = prepare_assets(
                str(config_path),
                presets_manifest_path=str(presets_manifest_path),
                output_dir=str(root / "assets"),
            )

            manifest = json.loads(result["manifest_path"].read_text(encoding="utf-8"))
            item = manifest["assets"][0]
            self.assertEqual(item["status"], "resolved_preset")
            self.assertEqual(item["asset_ref"], "SFX_UI_CONFIRM")


if __name__ == "__main__":
    unittest.main()
