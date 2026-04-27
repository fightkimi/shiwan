"""
代码生成阶段素材注入器的不联网回归测试。
"""

import json
import tempfile
import unittest
from pathlib import Path

from src.builders.asset_injector import load_assets_for_template


class AssetInjectorTests(unittest.TestCase):
    def test_load_ready_assets_as_data_uri(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            assets_dir = Path(tmpdir) / "assets"
            (assets_dir / "images").mkdir(parents=True, exist_ok=True)
            (assets_dir / "images" / "bg.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"></svg>',
                encoding="utf-8",
            )
            manifest_path = assets_dir / "manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "version": "1.0",
                        "assets": [
                            {
                                "asset_id": "BG_MAIN",
                                "asset_role": "background_main",
                                "asset_type": "2d_image",
                                "source": "generate_2d",
                                "status": "generated_placeholder_2d",
                                "output_file": "images/bg.svg",
                            },
                            {
                                "asset_id": "WAITING",
                                "asset_role": "question_card",
                                "asset_type": "ui_element",
                                "source": "generate_2d",
                                "status": "pending_generate_2d",
                                "output_file": "images/waiting.svg",
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            assets = load_assets_for_template(str(manifest_path))

            self.assertTrue(assets["enabled"])
            self.assertIn("BG_MAIN", assets["by_id"])
            self.assertNotIn("WAITING", assets["by_id"])
            self.assertEqual(assets["by_id"]["BG_MAIN"]["mime_type"], "image/svg+xml")
            self.assertTrue(assets["by_id"]["BG_MAIN"]["data_uri"].startswith("data:image/svg+xml;base64,"))
            self.assertEqual(assets["summary"]["embedded_assets"], 1)
            self.assertEqual(assets["summary"]["skipped_assets"], 1)


    def test_no_manifest_path_returns_empty_context(self):
        """manifest_path 传 None / 空串：不该报错，返回空上下文，reason=not_provided。"""
        for empty_value in (None, ""):
            result = load_assets_for_template(empty_value)
            self.assertFalse(result["enabled"])
            self.assertEqual(result["by_id"], {})
            self.assertEqual(result["by_role"], {})
            self.assertEqual(result["summary"]["reason"], "not_provided")
            self.assertEqual(result["summary"]["embedded_assets"], 0)

    def test_missing_manifest_file_returns_empty_context(self):
        """manifest 路径不存在：降级为空上下文，reason=manifest_missing，不 raise。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bogus = Path(tmpdir) / "does_not_exist" / "manifest.json"
            result = load_assets_for_template(str(bogus))
            self.assertFalse(result["enabled"])
            self.assertEqual(result["summary"]["reason"], "manifest_missing")
            # 路径应该回显给调用方便于调试
            self.assertIn("does_not_exist", result["manifest_path"])

    def test_output_file_missing_on_disk_is_skipped(self):
        """manifest 里说素材就绪，但 output_file 文件实际不存在：跳过不报错。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            assets_dir = Path(tmpdir) / "assets"
            assets_dir.mkdir(parents=True, exist_ok=True)
            # 故意不写 images/ghost.svg 文件
            manifest_path = assets_dir / "manifest.json"
            manifest_path.write_text(
                json.dumps({
                    "version": "1.0",
                    "assets": [{
                        "asset_id": "GHOST",
                        "asset_role": "background_main",
                        "asset_type": "2d_image",
                        "source": "generate_2d",
                        "status": "generated_placeholder_2d",
                        "output_file": "images/ghost.svg",
                    }],
                }, ensure_ascii=False),
                encoding="utf-8",
            )

            result = load_assets_for_template(str(manifest_path))
            self.assertFalse(result["enabled"])
            self.assertEqual(result["by_id"], {})
            self.assertEqual(result["summary"]["skipped_assets"], 1)
            self.assertEqual(result["summary"]["ready_assets"], 0)

    def test_all_assets_pending_returns_no_ready_reason(self):
        """manifest 全是 pending 状态：空上下文，reason=no_ready_assets。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            assets_dir = Path(tmpdir) / "assets"
            assets_dir.mkdir(parents=True, exist_ok=True)
            manifest_path = assets_dir / "manifest.json"
            manifest_path.write_text(
                json.dumps({
                    "version": "1.0",
                    "assets": [
                        {
                            "asset_id": "A",
                            "asset_role": "r1",
                            "status": "pending_generate_2d",
                            "output_file": "a.svg",
                        },
                        {
                            "asset_id": "B",
                            "asset_role": "r2",
                            "status": "missing_preset_ref",
                            "output_file": "b.png",
                        },
                    ],
                }, ensure_ascii=False),
                encoding="utf-8",
            )

            result = load_assets_for_template(str(manifest_path))
            self.assertFalse(result["enabled"])
            self.assertEqual(result["summary"]["reason"], "no_ready_assets")
            self.assertEqual(result["summary"]["skipped_assets"], 2)

    def test_malformed_asset_items_skipped_gracefully(self):
        """assets 数组里混了非 dict / 缺字段的项：整体不崩，坏项记 skipped。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            assets_dir = Path(tmpdir) / "assets"
            assets_dir.mkdir(parents=True, exist_ok=True)
            (assets_dir / "good.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8"
            )
            manifest_path = assets_dir / "manifest.json"
            manifest_path.write_text(
                json.dumps({
                    "version": "1.0",
                    "assets": [
                        "not_a_dict",                            # 非 dict
                        {"status": "resolved_reuse"},            # 缺 asset_id / output_file
                        {"asset_id": "NO_OUT", "status": "resolved_reuse"},  # 缺 output_file
                        {                                         # 正常项
                            "asset_id": "OK",
                            "asset_role": "background_main",
                            "status": "resolved_reuse",
                            "output_file": "good.svg",
                        },
                    ],
                }, ensure_ascii=False),
                encoding="utf-8",
            )

            result = load_assets_for_template(str(manifest_path))
            self.assertTrue(result["enabled"])
            self.assertIn("OK", result["by_id"])
            self.assertEqual(result["summary"]["embedded_assets"], 1)
            self.assertEqual(result["summary"]["skipped_assets"], 3)

    def test_by_role_groups_multiple_assets_with_same_role(self):
        """同一 role 下多个素材：by_role[role] 是一个 list，顺序保留。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            assets_dir = Path(tmpdir) / "assets"
            assets_dir.mkdir(parents=True, exist_ok=True)
            (assets_dir / "a.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8"
            )
            (assets_dir / "b.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8"
            )
            manifest_path = assets_dir / "manifest.json"
            manifest_path.write_text(
                json.dumps({
                    "version": "1.0",
                    "assets": [
                        {
                            "asset_id": "CARD_A",
                            "asset_role": "question_card",
                            "status": "resolved_reuse",
                            "output_file": "a.svg",
                        },
                        {
                            "asset_id": "CARD_B",
                            "asset_role": "question_card",
                            "status": "resolved_reuse",
                            "output_file": "b.svg",
                        },
                    ],
                }, ensure_ascii=False),
                encoding="utf-8",
            )

            result = load_assets_for_template(str(manifest_path))
            self.assertIn("question_card", result["by_role"])
            self.assertEqual(len(result["by_role"]["question_card"]), 2)
            ids_in_order = [e["asset_id"] for e in result["by_role"]["question_card"]]
            self.assertEqual(ids_in_order, ["CARD_A", "CARD_B"])


if __name__ == "__main__":
    unittest.main()
