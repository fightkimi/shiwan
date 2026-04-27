"""
本地工作台服务的不联网回归测试。
"""

import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from src.utils import dump_yaml
from src.workbench_server import (
    JOBS,
    JOBS_LOCK,
    JOB_LOG_ROOT,
    ROOT,
    WORKBENCH_HTML,
    _asset_gallery_from_manifest,
    asset_acceptance_report_from_config_path,
    asset_gallery_from_config_path,
    _client_brief_to_direction_text,
    _job_snapshot,
    _list_input_files,
    _list_workbench_providers,
    _safe_project_path,
    _safe_view_path,
    _start_job,
    run_full_from_payload,
    build_existing_from_payload,
)


class WorkbenchServerTests(unittest.TestCase):
    def setUp(self):
        with JOBS_LOCK:
            JOBS.clear()

    def tearDown(self):
        with JOBS_LOCK:
            JOBS.clear()

    def test_workbench_html_contains_core_actions(self):
        self.assertIn("PlayMaker 试玩广告生成器", WORKBENCH_HTML)
        self.assertIn("run-full", WORKBENCH_HTML)
        self.assertIn("build-existing", WORKBENCH_HTML)
        self.assertIn("providerSelect", WORKBENCH_HTML)
        self.assertIn("生成试玩广告", WORKBENCH_HTML)
        self.assertIn("打开上次项目", WORKBENCH_HTML)
        self.assertIn("生成选项", WORKBENCH_HTML)
        self.assertIn("生成进度与交付物", WORKBENCH_HTML)
        self.assertIn("快速生成页面文案", WORKBENCH_HTML)
        self.assertIn("客户预览", WORKBENCH_HTML)
        self.assertIn("买量试玩生成平台", WORKBENCH_HTML)
        self.assertIn("项目简报", WORKBENCH_HTML)
        self.assertIn("创意管理", WORKBENCH_HTML)
        self.assertIn("creativeUserFilter", WORKBENCH_HTML)
        self.assertIn("creativeCategoryFilter", WORKBENCH_HTML)
        self.assertIn("creativeTypeFilter", WORKBENCH_HTML)
        self.assertIn("creativePlatformFilter", WORKBENCH_HTML)
        self.assertIn("重置筛选", WORKBENCH_HTML)
        self.assertIn("资产验收", WORKBENCH_HTML)
        self.assertIn("assetGallery", WORKBENCH_HTML)
        self.assertIn("assetProjectSelect", WORKBENCH_HTML)
        self.assertIn("可预览素材", WORKBENCH_HTML)
        self.assertIn("打开并预览", WORKBENCH_HTML)
        self.assertIn("生成验收清单", WORKBENCH_HTML)
        self.assertIn("/api/assets-report", WORKBENCH_HTML)
        self.assertIn("生成候选", WORKBENCH_HTML)
        self.assertIn("使用最新候选", WORKBENCH_HTML)
        self.assertIn("/api/assets/generate-candidates", WORKBENCH_HTML)
        self.assertIn("需替换 mock", WORKBENCH_HTML)
        self.assertIn("当前为本地 mock", WORKBENCH_HTML)
        self.assertIn('data-view="creative"', WORKBENCH_HTML)
        self.assertIn('data-view="assets"', WORKBENCH_HTML)
        self.assertIn("creativeLibraryList", WORKBENCH_HTML)
        self.assertNotIn("<span>素材库</span>", WORKBENCH_HTML)
        self.assertIn("买量目标", WORKBENCH_HTML)
        self.assertIn("client_brief", WORKBENCH_HTML)

    def test_safe_project_path_rejects_outside_project(self):
        with self.assertRaises(ValueError):
            _safe_project_path("/etc/passwd")

    def test_view_path_rejects_env_file(self):
        with self.assertRaises(ValueError):
            _safe_view_path(".env")

    def test_list_input_files_has_examples(self):
        items = _list_input_files()
        paths = [item["path"] for item in items]
        self.assertIn("inputs/example_quiz.yaml", paths)

    def test_workbench_provider_list_hides_unimplemented_adapters(self):
        providers = _list_workbench_providers()
        names = [item["path"] for item in providers]
        self.assertIn("minimax", names)
        self.assertIn("doubao", names)
        self.assertNotIn("kimi", names)
        self.assertNotIn("claude", names)

    def test_client_brief_to_direction_text_formats_high_priority_context(self):
        text = _client_brief_to_direction_text(
            {
                "client_name": "某 SLG 新游",
                "product_category": "SLG",
                "target_audience": "25-40 岁男性",
                "campaign_goal": "拉新下载",
                "avoid": "不要血腥",
            }
        )
        self.assertIn("甲方项目 brief", text)
        self.assertIn("某 SLG 新游", text)
        self.assertIn("目标用户：25-40 岁男性", text)
        self.assertIn("避免方向：不要血腥", text)

    def test_start_job_records_completed_result(self):
        job_id = _start_job("测试任务", lambda payload: {"echo": payload["value"]}, {"value": 7})
        job = None
        for _ in range(20):
            job = _job_snapshot(job_id)
            if job["status"] == "completed":
                break
            time.sleep(0.01)
        self.assertIsNotNone(job)
        self.assertEqual(job["status"], "completed")
        self.assertEqual(job["result"]["echo"], 7)

    def test_start_job_persists_failure_log(self):
        def boom(_payload):
            raise RuntimeError("模拟失败")

        job_id = _start_job("失败任务", boom, {"value": 9})
        job = None
        for _ in range(50):
            job = _job_snapshot(job_id)
            if job["status"] == "failed":
                break
            time.sleep(0.01)

        self.assertIsNotNone(job)
        self.assertEqual(job["status"], "failed")
        self.assertIn("错误日志：", job["error"])
        log_path = JOB_LOG_ROOT / job_id / "job_error.txt"
        self.assertTrue(log_path.exists())
        content = log_path.read_text(encoding="utf-8")
        self.assertIn("模拟失败", content)
        self.assertIn('"value": 9', content)

    def test_workbench_html_sends_async_header(self):
        self.assertIn("X-Workbench-Async", WORKBENCH_HTML)

    def test_start_job_reuses_running_job(self):
        with JOBS_LOCK:
            JOBS["running-test"] = {
                "id": "running-test",
                "name": "占用任务",
                "status": "running",
            }
        job_id = _start_job("第二个任务", lambda payload: payload, {})
        self.assertEqual(job_id, "running-test")
        with JOBS_LOCK:
            JOBS.pop("running-test", None)

    def test_build_existing_from_payload_generates_playable(self):
        outputs_dir = ROOT / "outputs"
        outputs_dir.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=outputs_dir) as tmpdir:
            run_dir = Path(tmpdir)
            config_path = run_dir / "playable_config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "template_id": "TPL_QUIZ_HTML",
                        "params": {"background_style": "mystical"},
                        "slots": {},
                        "size_budget": {"tier": "standard_5mb"},
                        "asset_plan": {
                            "assets": [
                                {
                                    "asset_id": "QUIZ_BG_MAIN",
                                    "asset_role": "background_main",
                                    "asset_type": "2d_image",
                                    "source": "generate_2d",
                                    "description": "workbench test background",
                                }
                            ]
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            dump_yaml(
                {
                    "style_preference": "东方水墨",
                    "brand_colors": ["#17342E", "#F0B35A"],
                    "size_tier": "standard_5mb",
                },
                run_dir / "input_snapshot.yaml",
            )

            result = build_existing_from_payload(
                {
                    "config_path": str(config_path.relative_to(ROOT)),
                    "use_fixtures": True,
                }
            )

            self.assertTrue((run_dir / "playable.html").exists())
            self.assertTrue((run_dir / "assets" / "manifest.json").exists())
            self.assertEqual(result["summary"]["embedded_assets"], 1)
            self.assertEqual(len(result["asset_gallery"]["items"]), 1)
            self.assertTrue(result["asset_gallery"]["items"][0]["previewable"])
            html = (run_dir / "playable.html").read_text(encoding="utf-8")
            self.assertIn("data:image/svg+xml;base64,", html)

    def test_asset_gallery_uses_glb_preview_file(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "outputs") as tmpdir:
            assets_dir = Path(tmpdir) / "assets"
            (assets_dir / "models").mkdir(parents=True)
            (assets_dir / "previews").mkdir(parents=True)
            (assets_dir / "models" / "chicken.glb").write_bytes(b"glTF-demo")
            (assets_dir / "previews" / "chicken_preview.svg").write_text(
                "<svg><text>GLB PREVIEW</text></svg>",
                encoding="utf-8",
            )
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
                                "preview_file": "previews/chicken_preview.svg",
                                "actual_size_kb": 1.2,
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            gallery = _asset_gallery_from_manifest(manifest_path)
            item = gallery["items"][0]
            self.assertTrue(item["is_3d"])
            self.assertTrue(item["previewable"])
            self.assertTrue(item["preview_path"].endswith("previews/chicken_preview.svg"))

    def test_asset_gallery_from_config_path_reads_project_manifest(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "outputs") as tmpdir:
            run_dir = Path(tmpdir)
            config_path = run_dir / "playable_config.json"
            config_path.write_text('{"template_id":"TPL_3D_ISO_FARM"}', encoding="utf-8")
            assets_dir = run_dir / "assets"
            (assets_dir / "images").mkdir(parents=True)
            (assets_dir / "images" / "bg.svg").write_text("<svg></svg>", encoding="utf-8")
            (assets_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "summary": {"total_assets": 1},
                        "assets": [
                            {
                                "asset_id": "BG",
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

            gallery = asset_gallery_from_config_path(config_path)
            self.assertEqual(gallery["message"], "ok")
            self.assertEqual(gallery["items"][0]["asset_id"], "BG")
            self.assertTrue(gallery["items"][0]["previewable"])

    def test_asset_acceptance_report_writes_markdown(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "outputs") as tmpdir:
            run_dir = Path(tmpdir)
            config_path = run_dir / "playable_config.json"
            config_path.write_text('{"template_id":"TPL_3D_ISO_FARM"}', encoding="utf-8")
            assets_dir = run_dir / "assets"
            (assets_dir / "models").mkdir(parents=True)
            (assets_dir / "previews").mkdir(parents=True)
            (assets_dir / "models" / "animal.glb").write_bytes(b"glTF-demo")
            (assets_dir / "previews" / "animal_preview.svg").write_text("<svg></svg>", encoding="utf-8")
            (assets_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "summary": {"total_assets": 1},
                        "assets": [
                            {
                                "asset_id": "ANIMAL",
                                "asset_role": "animal_actor",
                                "asset_type": "3d_model",
                                "source": "generate_3d",
                                "status": "generated_placeholder_3d",
                                "output_file": "models/animal.glb",
                                "preview_file": "previews/animal_preview.svg",
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            report = asset_acceptance_report_from_config_path(config_path)
            report_path = run_dir / "asset_acceptance_report.md"
            self.assertTrue(report_path.exists())
            self.assertIn("# 资产验收清单", report["content"])
            self.assertIn("需替换 mock", report["content"])
            self.assertEqual(report["summary"]["mock_assets"], 1)

    def test_build_existing_from_payload_falls_back_from_unimplemented_template(self):
        outputs_dir = ROOT / "outputs"
        outputs_dir.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=outputs_dir) as tmpdir:
            run_dir = Path(tmpdir)
            config_path = run_dir / "playable_config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "template_id": "TPL_TAP",
                        "params": {"duration_seconds": 60},
                        "slots": {},
                        "size_budget": {"tier": "standard_5mb"},
                        "asset_plan": {
                            "assets": [
                                {
                                    "asset_id": "BG_MAIN",
                                    "asset_role": "background_main",
                                    "asset_type": "2d_image",
                                    "source": "generate_2d",
                                    "description": "fallback background",
                                }
                            ]
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = build_existing_from_payload(
                {
                    "config_path": str(config_path.relative_to(ROOT)),
                    "use_fixtures": True,
                }
            )

            updated_config = json.loads(config_path.read_text(encoding="utf-8"))
            self.assertEqual(updated_config["original_template_id"], "TPL_TAP")
            self.assertEqual(updated_config["template_id"], "TPL_DRAG")
            self.assertTrue((run_dir / "playable_config.original_TPL_TAP.json").exists())
            self.assertTrue((run_dir / "playable.html").exists())
            self.assertEqual(result["summary"]["template_id"], "TPL_DRAG")

    def test_run_full_from_payload_surfaces_spec_parse_error(self):
        workbench_root = ROOT / "outputs" / "workbench"
        workbench_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=workbench_root) as tmpdir:
            run_dir = Path(tmpdir)
            dump_yaml({"demo": True}, run_dir / "input_snapshot.yaml")
            dump_yaml({"proposals": []}, run_dir / "creative_proposals.yaml")
            spec_path = run_dir / "playable_spec_P001.md"
            spec_path.write_text("# demo spec\n", encoding="utf-8")
            debug_path = run_dir / "playable_config_debug.txt"
            debug_path.write_text('{"template_id": "TPL_QUIZ_HTML"\n', encoding="utf-8")

            fake_stage_a = {
                "output_dir": str(run_dir),
                "spec": {
                    "spec_path": spec_path,
                    "config_path": None,
                    "config_debug_path": debug_path,
                    "split_info": {
                        "parse_error": "JSON 解析失败：Expecting ',' delimiter",
                    },
                },
            }

            with patch("src.workbench_server.run_pipeline", return_value=fake_stage_a):
                with self.assertRaises(FileNotFoundError) as ctx:
                    run_full_from_payload(
                        {
                            "input_path": "inputs/example_quiz.yaml",
                            "proposal_id": "P001",
                            "use_fixtures": True,
                            "provider": "",
                        }
                    )

            message = str(ctx.exception)
            self.assertIn("上游原因：JSON 解析失败", message)
            self.assertIn("playable_config_debug.txt", message)


if __name__ == "__main__":
    unittest.main()
