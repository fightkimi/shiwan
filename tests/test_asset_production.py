"""
资产生产候选链路的不联网回归测试。
"""

import json
import tempfile
import unittest
from pathlib import Path

from src.asset_production import generate_candidates_for_asset, select_candidate_for_asset


class AssetProductionTests(unittest.TestCase):
    def test_generate_and_select_2d_candidate(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            assets_dir = Path(tmpdir) / "assets"
            assets_dir.mkdir(parents=True)
            manifest_path = assets_dir / "manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "summary": {"total_assets": 1},
                        "assets": [
                            {
                                "asset_id": "BG_MAIN",
                                "asset_role": "background_main",
                                "asset_type": "2d_image",
                                "source": "generate_2d",
                                "status": "generated_placeholder_2d",
                                "output_file": "images/bg_main.svg",
                                "description": "low poly background",
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = generate_candidates_for_asset(str(manifest_path), "BG_MAIN", count=2)

            self.assertEqual(len(result["candidates"]), 2)
            candidate_id = result["candidates"][0]["candidate_id"]
            candidate_file = assets_dir / result["candidates"][0]["output_file"]
            self.assertTrue(candidate_file.exists())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            asset = manifest["assets"][0]
            self.assertEqual(len(asset["candidates"]), 2)

            selected = select_candidate_for_asset(str(manifest_path), "BG_MAIN", candidate_id)

            self.assertEqual(selected["candidate_id"], candidate_id)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            asset = manifest["assets"][0]
            self.assertEqual(asset["status"], "selected_candidate")
            self.assertEqual(asset["source"], "candidate")
            self.assertEqual(asset["selected_candidate_id"], candidate_id)
            self.assertIn("selected_candidate", manifest["summary"]["status_counts"])

    def test_generate_3d_candidate_has_preview(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            assets_dir = Path(tmpdir) / "assets"
            assets_dir.mkdir(parents=True)
            manifest_path = assets_dir / "manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "summary": {"total_assets": 1},
                        "assets": [
                            {
                                "asset_id": "CHICKEN",
                                "asset_role": "animal_actor",
                                "asset_type": "3d_model",
                                "source": "generate_3d",
                                "status": "generated_placeholder_3d",
                                "output_file": "models/chicken.glb",
                                "description": "cute low poly chicken",
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = generate_candidates_for_asset(str(manifest_path), "CHICKEN", count=1)

            candidate = result["candidates"][0]
            self.assertTrue((assets_dir / candidate["output_file"]).exists())
            self.assertTrue((assets_dir / candidate["preview_file"]).exists())


if __name__ == "__main__":
    unittest.main()
