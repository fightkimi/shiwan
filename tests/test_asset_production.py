"""
资产生产候选链路的不联网回归测试。
"""

import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.asset_production import generate_candidates_for_asset, select_candidate_for_asset, upload_asset_for_manifest
from src.asset_providers.image_2d_http import Image2DHTTPAssetProvider


class FakeHTTPResponse:
    def __init__(self, payload, headers=None, raw_bytes=None):
        self.payload = payload
        self.headers = headers or {}
        self.raw_bytes = raw_bytes

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        if self.raw_bytes is not None:
            return self.raw_bytes
        return json.dumps(self.payload).encode("utf-8")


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
            self.assertEqual(result["candidates"][0]["quality_status"], "ready")
            self.assertEqual(result["candidates"][0]["quality_label"], "可用")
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

    def test_upload_official_asset_updates_manifest(self):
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
                                "description": "background",
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            svg = b"<svg><text>official</text></svg>"
            result = upload_asset_for_manifest(
                str(manifest_path),
                "BG_MAIN",
                file_name="../official bg.svg",
                content_base64=base64.b64encode(svg).decode("ascii"),
            )

            output_file = result["output_file"]
            self.assertTrue(output_file.startswith("uploads/BG_MAIN/"))
            self.assertTrue((assets_dir / output_file).exists())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            asset = manifest["assets"][0]
            self.assertEqual(asset["status"], "uploaded_asset")
            self.assertEqual(asset["source"], "upload")
            self.assertEqual(asset["preview_file"], output_file)
            self.assertIn("uploaded_asset", manifest["summary"]["status_counts"])

    def test_image_2d_provider_requires_env(self):
        with patch.dict(
            "os.environ",
            {
                "PLAYMAKER_IMAGE_API_URL": "",
                "PLAYMAKER_IMAGE_API_KEY": "",
                "PLAYMAKER_IMAGE_MODEL": "",
            },
            clear=False,
        ):
            provider = Image2DHTTPAssetProvider()
            with self.assertRaises(RuntimeError) as ctx:
                provider.generate_candidates(
                    asset={
                        "asset_id": "BG_MAIN",
                        "asset_role": "background_main",
                        "asset_type": "2d_image",
                        "description": "background",
                    },
                    assets_dir=Path(tempfile.mkdtemp()),
                    count=1,
                )
            self.assertIn("2D 图像生成服务未配置", str(ctx.exception))

    def test_image_2d_provider_generates_candidate_from_http_response(self):
        image_bytes = b"fake-image-bytes"
        response_payload = {"data": [{"b64_json": base64.b64encode(image_bytes).decode("ascii")}]}

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch.dict(
                "os.environ",
                {
                    "PLAYMAKER_IMAGE_API_URL": "https://example.test/v1/images/generations",
                    "PLAYMAKER_IMAGE_API_KEY": "test-key",
                    "PLAYMAKER_IMAGE_MODEL": "test-image-model",
                    "PLAYMAKER_IMAGE_SIZE": "512x512",
                },
                clear=False,
            ), patch("urllib.request.urlopen", return_value=FakeHTTPResponse(response_payload)) as mock_urlopen:
                provider = Image2DHTTPAssetProvider()
                candidates = provider.generate_candidates(
                    asset={
                        "asset_id": "BG_MAIN",
                        "asset_role": "background_main",
                        "asset_type": "2d_image",
                        "description": "low poly farm background",
                    },
                    assets_dir=Path(tmpdir),
                    count=1,
                )

            self.assertEqual(len(candidates), 1)
            self.assertEqual(candidates[0].provider, "image_2d_http")
            self.assertTrue((Path(tmpdir) / candidates[0].output_file).exists())
            self.assertEqual((Path(tmpdir) / candidates[0].output_file).read_bytes(), image_bytes)
            self.assertTrue(mock_urlopen.called)

    def test_image_2d_provider_supports_url_response(self):
        png_bytes = b"\x89PNG\r\n\x1a\nfake-png"
        response_payload = {"data": [{"url": "https://cdn.example.test/generated.png"}]}

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch.dict(
                "os.environ",
                {
                    "PLAYMAKER_IMAGE_API_URL": "https://example.test/v1/images/generations",
                    "PLAYMAKER_IMAGE_API_KEY": "test-key",
                    "PLAYMAKER_IMAGE_MODEL": "test-image-model",
                    "PLAYMAKER_IMAGE_SIZE": "auto",
                    "PLAYMAKER_IMAGE_RESPONSE_FORMAT": "url",
                },
                clear=False,
            ), patch(
                "urllib.request.urlopen",
                side_effect=[
                    FakeHTTPResponse(response_payload),
                    FakeHTTPResponse({}, headers={"Content-Type": "image/png"}, raw_bytes=png_bytes),
                ],
            ) as mock_urlopen:
                provider = Image2DHTTPAssetProvider()
                candidates = provider.generate_candidates(
                    asset={
                        "asset_id": "UI_BUTTON",
                        "asset_role": "ui_element",
                        "asset_type": "ui_image",
                        "description": "green install button",
                    },
                    assets_dir=Path(tmpdir),
                    count=1,
                )

            self.assertEqual(len(candidates), 1)
            self.assertTrue(candidates[0].output_file.endswith(".png"))
            metadata_path = Path(tmpdir) / "candidates" / "ui_button" / "ui_button_ai2d_01.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            self.assertEqual(metadata["size"], "1024x1024")
            self.assertEqual(metadata["source"], "url")
            self.assertEqual(mock_urlopen.call_count, 2)


if __name__ == "__main__":
    unittest.main()
