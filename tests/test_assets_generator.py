"""
最小 2D 占位生成器的不联网回归测试。
"""

import json
import tempfile
import unittest
from pathlib import Path

from src.assets_generator import generate_placeholder_assets


def _read_glb_json(path: Path):
    """
    读取 GLB 的 JSON chunk，供测试确认模型元数据。
    """
    data = path.read_bytes()
    json_len = int.from_bytes(data[12:16], "little")
    json_type = data[16:20]
    if json_type != b"JSON":
        raise AssertionError(f"unexpected GLB first chunk: {json_type!r}")
    return json.loads(data[20 : 20 + json_len].decode("utf-8"))


class AssetsGeneratorTests(unittest.TestCase):
    def test_generate_2d_placeholder_and_update_manifest(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            assets_dir = Path(tmpdir) / "assets"
            assets_dir.mkdir(parents=True, exist_ok=True)
            manifest_path = assets_dir / "manifest.json"
            tasks_path = assets_dir / "generation_tasks.json"

            manifest_path.write_text(
                json.dumps(
                    {
                        "version": "1.0",
                        "summary": {
                            "total_assets": 2,
                            "status_counts": {
                                "pending_generate_2d": 1,
                                "pending_generate_3d": 1,
                            },
                        },
                        "assets": [
                            {
                                "asset_id": "QUIZ_CARD",
                                "asset_role": "question_card",
                                "asset_type": "ui_element",
                                "source": "generate_2d",
                                "status": "pending_generate_2d",
                                "output_file": "images/quiz_card.webp",
                                "description": "ornate question card ui",
                            },
                            {
                                "asset_id": "MODEL_01",
                                "asset_role": "animal_actor",
                                "asset_type": "3d_model",
                                "source": "generate_3d",
                                "status": "pending_generate_3d",
                                "output_file": "models/model_01.glb",
                                "description": "cute low poly chicken",
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            tasks_path.write_text(
                json.dumps(
                    {
                        "version": "1.0",
                        "summary": {
                            "total_tasks": 2,
                            "by_kind": {"generate_2d": 1, "generate_3d": 1},
                        },
                        "tasks": [
                            {
                                "task_id": "GEN_001",
                                "asset_id": "QUIZ_CARD",
                                "kind": "generate_2d",
                                "asset_type": "ui_element",
                                "asset_role": "question_card",
                                "target_file": "images/quiz_card.webp",
                                "description": "ornate question card ui",
                                "style_hint": "eastern_mystic",
                                "brand_colors": ["#4A148C", "#F5F0E8"],
                                "size_tier": "standard_5mb",
                                "prompt_text": "Generate ornate question card ui",
                                "status": "queued",
                            },
                            {
                                "task_id": "GEN_002",
                                "asset_id": "MODEL_01",
                                "kind": "generate_3d",
                                "asset_type": "3d_model",
                                "asset_role": "animal_actor",
                                "target_file": "models/model_01.glb",
                                "description": "cute low poly chicken",
                                "status": "queued",
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = generate_placeholder_assets(str(tasks_path))

            self.assertTrue(result["results_path"].exists())
            svg_path = assets_dir / "images" / "quiz_card.svg"
            self.assertTrue(svg_path.exists())
            svg_text = svg_path.read_text(encoding="utf-8")
            self.assertIn("QUIZ_CARD", svg_text)
            self.assertIn("MOCK ASSET", svg_text)
            self.assertIn("INTERFACE CARD", svg_text)
            self.assertNotIn("PLACEHOLDER", svg_text)

            updated_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            assets = {item["asset_id"]: item for item in updated_manifest["assets"]}
            self.assertEqual(assets["QUIZ_CARD"]["status"], "generated_placeholder_2d")
            self.assertEqual(assets["QUIZ_CARD"]["output_file"], "images/quiz_card.svg")
            self.assertEqual(assets["MODEL_01"]["status"], "generated_placeholder_3d")
            self.assertEqual(assets["MODEL_01"]["output_file"], "models/model_01.glb")
            self.assertEqual(assets["MODEL_01"]["preview_file"], "previews/model_01_preview.svg")
            self.assertEqual(
                updated_manifest["summary"]["status_counts"]["generated_placeholder_2d"],
                1,
            )
            self.assertEqual(
                updated_manifest["summary"]["status_counts"]["generated_placeholder_3d"],
                1,
            )
            glb_path = assets_dir / "models" / "model_01.glb"
            self.assertTrue(glb_path.exists())
            self.assertEqual(glb_path.read_bytes()[:4], b"glTF")
            preview_path = assets_dir / "previews" / "model_01_preview.svg"
            self.assertTrue(preview_path.exists())
            preview_text = preview_path.read_text(encoding="utf-8")
            self.assertIn("GLB PREVIEW", preview_text)
            self.assertIn("LOW POLY ANIMAL", preview_text)
            glb_json = _read_glb_json(glb_path)
            self.assertTrue(glb_json["extras"]["playmaker_procedural_mock"])
            self.assertGreaterEqual(glb_json["extras"]["primitive_count"], 4)
            self.assertIn("materials", glb_json)

            results = json.loads(result["results_path"].read_text(encoding="utf-8"))
            statuses = {item["asset_id"]: item["status"] for item in results["results"]}
            self.assertEqual(statuses["QUIZ_CARD"], "generated_placeholder_2d")
            self.assertEqual(statuses["MODEL_01"], "generated_placeholder_3d")
            self.assertEqual(results["summary"]["generated_placeholder_3d"], 1)
            model_result = next(item for item in results["results"] if item["asset_id"] == "MODEL_01")
            self.assertEqual(model_result["preview_file"], "previews/model_01_preview.svg")


if __name__ == "__main__":
    unittest.main()
