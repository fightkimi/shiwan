"""
本地工作台服务的不联网回归测试。
"""

import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from src.creative_library import summarize_creative_library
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
    asset_library_summary,
    _client_brief_to_direction_text,
    _job_snapshot,
    _list_input_files,
    _list_asset_generation_providers,
    _list_workbench_providers,
    _safe_project_path,
    _safe_view_path,
    _start_job,
    _template_preset_direction_text,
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
        self.assertIn("试玩创意", WORKBENCH_HTML)
        self.assertIn("templatePresetSelect", WORKBENCH_HTML)
        self.assertIn("甲方项目", WORKBENCH_HTML)
        self.assertIn("创意约束", WORKBENCH_HTML)
        self.assertIn("生成创意方案、试玩脚本、素材清单和客户预览页", WORKBENCH_HTML)
        self.assertIn("生成新试玩", WORKBENCH_HTML)
        self.assertIn("打开已有项目", WORKBENCH_HTML)
        self.assertIn("继续已有项目", WORKBENCH_HTML)
        self.assertIn("生成选项", WORKBENCH_HTML)
        self.assertIn("生成进度与交付物", WORKBENCH_HTML)
        self.assertIn("优先生成稳定预览稿", WORKBENCH_HTML)
        self.assertIn("template_preset", WORKBENCH_HTML)
        self.assertIn("refreshTemplateOptionsFromCreativeLibrary", WORKBENCH_HTML)
        self.assertIn("idea.name", WORKBENCH_HTML)
        self.assertNotIn("产品资料", WORKBENCH_HTML)
        self.assertNotIn("打开上次项目", WORKBENCH_HTML)
        self.assertNotIn("素材 mock", WORKBENCH_HTML)
        self.assertNotIn("本地生成", WORKBENCH_HTML)
        self.assertNotIn("这不是客户资料选择", WORKBENCH_HTML)
        self.assertNotIn("不消耗创意模型", WORKBENCH_HTML)
        self.assertNotIn("固定填槽", WORKBENCH_HTML)
        self.assertNotIn("选择本次广告的核心互动形式", WORKBENCH_HTML)
        self.assertNotIn("用于匹配品类、人群与投放平台", WORKBENCH_HTML)
        self.assertNotIn("补充必须呈现和需要规避的内容", WORKBENCH_HTML)
        self.assertNotIn("玩法说明：", WORKBENCH_HTML)
        self.assertIn("客户预览", WORKBENCH_HTML)
        self.assertIn("买量试玩生成平台", WORKBENCH_HTML)
        self.assertIn("项目简报", WORKBENCH_HTML)
        self.assertIn("创意管理", WORKBENCH_HTML)
        self.assertIn("creativeUserFilter", WORKBENCH_HTML)
        self.assertIn("creativeCategoryFilter", WORKBENCH_HTML)
        self.assertIn("creativeTypeFilter", WORKBENCH_HTML)
        self.assertIn("creativePlatformFilter", WORKBENCH_HTML)
        self.assertIn("creativeSortSelect", WORKBENCH_HTML)
        self.assertIn("排序规则", WORKBENCH_HTML)
        self.assertIn("RPG / 策略优先", WORKBENCH_HTML)
        self.assertIn("sortCreativeIdeas", WORKBENCH_HTML)
        self.assertIn("转化参考", WORKBENCH_HTML)
        self.assertIn("目标用户", WORKBENCH_HTML)
        self.assertIn("适用品类", WORKBENCH_HTML)
        self.assertIn("重置筛选", WORKBENCH_HTML)
        self.assertIn("creativeSelectedPanel", WORKBENCH_HTML)
        self.assertIn("selectedCreativeHint", WORKBENCH_HTML)
        self.assertIn("data-apply-creative", WORKBENCH_HTML)
        self.assertIn("用于生成", WORKBENCH_HTML)
        self.assertIn("applyCreativeIdeaToGenerate", WORKBENCH_HTML)
        self.assertIn("creativeDirectionTextFromIdea", WORKBENCH_HTML)
        self.assertIn("已应用创意", WORKBENCH_HTML)
        self.assertIn("creativeDetailOverlay", WORKBENCH_HTML)
        self.assertIn("openCreativeDetail", WORKBENCH_HTML)
        self.assertIn("美术资源拆解", WORKBENCH_HTML)
        self.assertIn("玩法参考（样例）", WORKBENCH_HTML)
        self.assertIn("data-open-creative-detail", WORKBENCH_HTML)
        self.assertIn("参考指数", WORKBENCH_HTML)
        self.assertIn("样例参考", WORKBENCH_HTML)
        self.assertIn("idea-source", WORKBENCH_HTML)
        self.assertIn("idea-desc", WORKBENCH_HTML)
        self.assertNotIn("点击指数", WORKBENCH_HTML)
        self.assertIn("资产库", WORKBENCH_HTML)
        self.assertIn("assetLibraryList", WORKBENCH_HTML)
        self.assertIn("assetLibrarySearchInput", WORKBENCH_HTML)
        self.assertIn("assetLibraryTypeFilter", WORKBENCH_HTML)
        self.assertIn("assetLibraryStatusFilter", WORKBENCH_HTML)
        self.assertIn("assetLibraryProjectFilter", WORKBENCH_HTML)
        self.assertIn("/api/asset-library", WORKBENCH_HTML)
        self.assertIn("跨项目可复用", WORKBENCH_HTML)
        self.assertIn("assetGallery", WORKBENCH_HTML)
        self.assertIn("assetReadiness", WORKBENCH_HTML)
        self.assertIn("交付状态", WORKBENCH_HTML)
        self.assertIn("素材仍需处理", WORKBENCH_HTML)
        self.assertIn("素材已可进入预览评审", WORKBENCH_HTML)
        self.assertIn("assetProviderLabel", WORKBENCH_HTML)
        self.assertIn("2D 图像生成服务", WORKBENCH_HTML)
        self.assertIn("candidate-quality", WORKBENCH_HTML)
        self.assertIn("可预览素材", WORKBENCH_HTML)
        self.assertIn("生成验收清单", WORKBENCH_HTML)
        self.assertIn("/api/assets-report", WORKBENCH_HTML)
        self.assertIn("生成候选", WORKBENCH_HTML)
        self.assertIn("生成 3 个候选", WORKBENCH_HTML)
        self.assertIn("上传正式素材", WORKBENCH_HTML)
        self.assertIn("rebuildPreviewAfterAssetChange", WORKBENCH_HTML)
        self.assertIn("预览已刷新", WORKBENCH_HTML)
        self.assertIn("使用最新候选", WORKBENCH_HTML)
        self.assertIn("候选素材", WORKBENCH_HTML)
        self.assertIn("不再只能使用最新候选", WORKBENCH_HTML)
        self.assertIn("/api/assets/generate-candidates", WORKBENCH_HTML)
        self.assertIn("/api/assets/upload", WORKBENCH_HTML)
        self.assertIn("待替换素材", WORKBENCH_HTML)
        self.assertIn("建议替换为正式美术素材", WORKBENCH_HTML)
        self.assertIn('data-view="creative"', WORKBENCH_HTML)
        self.assertIn('data-view="assets"', WORKBENCH_HTML)
        self.assertIn("creativeLibraryList", WORKBENCH_HTML)
        self.assertNotIn("<span>素材库</span>", WORKBENCH_HTML)
        self.assertIn("买量目标", WORKBENCH_HTML)
        self.assertIn("client_brief", WORKBENCH_HTML)

    def test_template_preset_direction_blocks_mystic_anchor_for_drag(self):
        text = _template_preset_direction_text("drag_sort")
        self.assertIn("拖拽整理", text)
        self.assertIn("禁止生成命理、灵符、神龛", text)

    def test_creative_library_contains_detail_schema_and_uploaded_excel_ideas(self):
        library = summarize_creative_library()
        ideas = {item["id"]: item for item in library["ideas"]}
        self.assertIn("idea_wool_factory", ideas)
        self.assertIn("idea_beast_battlefield", ideas)
        self.assertIn("idea_recruit_plunder", ideas)
        detail = ideas["idea_recruit_plunder"]["detail"]
        self.assertIn("rule_points", detail)
        self.assertIn("interface_details", detail)
        self.assertIn("art_assets", detail)
        self.assertGreaterEqual(len(detail["art_assets"]), 6)
        self.assertIn("招募", detail["gameplay_intro"])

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
        self.assertIn("inputs/example_casual_sort.yaml", paths)
        self.assertIn("inputs/example_farm_3d.yaml", paths)
        farm = next(item for item in items if item["path"] == "inputs/example_farm_3d.yaml")
        self.assertEqual(farm["label"], "小镇农场经营")
        self.assertIn("模拟经营", farm["category"])
        self.assertIn("泛休闲用户", farm["audience"])
        self.assertIn("低多边形 3D", farm["style"])

    def test_workbench_provider_list_hides_unimplemented_adapters(self):
        providers = _list_workbench_providers()
        names = [item["path"] for item in providers]
        self.assertIn("minimax", names)
        self.assertIn("doubao", names)
        self.assertNotIn("kimi", names)
        self.assertNotIn("claude", names)

    def test_asset_generation_provider_list_has_mock_and_2d_http(self):
        providers = _list_asset_generation_providers()
        names = [item["path"] for item in providers]
        self.assertIn("local_mock", names)
        self.assertIn("image_2d_http", names)
        labels = {item["path"]: item["label"] for item in providers}
        self.assertEqual(labels["local_mock"], "系统生成")
        self.assertEqual(labels["image_2d_http"], "2D 图像生成服务")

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

    def test_asset_library_summary_collects_project_assets(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "outputs") as tmpdir:
            run_dir = Path(tmpdir)
            config_path = run_dir / "playable_config.json"
            config_path.write_text('{"template_id":"TPL_3D_ISO_FARM"}', encoding="utf-8")
            assets_dir = run_dir / "assets"
            (assets_dir / "images").mkdir(parents=True)
            (assets_dir / "images" / "library_bg.svg").write_text("<svg></svg>", encoding="utf-8")
            (assets_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "summary": {"total_assets": 1},
                        "assets": [
                            {
                                "asset_id": "LIBRARY_BG_TEST",
                                "asset_role": "background_main",
                                "asset_type": "2d_image",
                                "source": "upload",
                                "status": "uploaded_asset",
                                "output_file": "images/library_bg.svg",
                                "actual_size_kb": 0.1,
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            library = asset_library_summary()
            item = next((asset for asset in library["items"] if asset["asset_id"] == "LIBRARY_BG_TEST"), None)

            self.assertIsNotNone(item)
            self.assertTrue(item["previewable"])
            self.assertEqual(item["config_path"], str(config_path.relative_to(ROOT)))
            self.assertGreaterEqual(library["summary"]["total_assets"], 1)
            self.assertGreaterEqual(library["summary"]["reusable_assets"], 1)

    def test_asset_gallery_enriches_candidate_preview_paths(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "outputs") as tmpdir:
            assets_dir = Path(tmpdir) / "assets"
            candidate_dir = assets_dir / "candidates" / "bg"
            candidate_dir.mkdir(parents=True)
            (candidate_dir / "bg_cand_01.svg").write_text("<svg></svg>", encoding="utf-8")
            manifest_path = assets_dir / "manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "summary": {"total_assets": 1},
                        "assets": [
                            {
                                "asset_id": "BG",
                                "asset_role": "background_main",
                                "asset_type": "2d_image",
                                "source": "generate_2d",
                                "status": "selected_candidate",
                                "output_file": "candidates/bg/bg_cand_01.svg",
                                "selected_candidate_id": "bg_cand_01",
                                "candidates": [
                                    {
                                        "candidate_id": "bg_cand_01",
                                        "provider": "local_mock",
                                        "output_file": "candidates/bg/bg_cand_01.svg",
                                        "preview_file": "candidates/bg/bg_cand_01.svg",
                                        "status": "candidate_ready",
                                    }
                                ],
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            gallery = _asset_gallery_from_manifest(manifest_path)

            candidate = gallery["items"][0]["candidates"][0]
            self.assertTrue(candidate["exists"])
            self.assertTrue(candidate["previewable"])
            self.assertTrue(candidate["selected"])
            self.assertIn("quality_status", candidate)
            self.assertTrue(candidate["preview_path"].endswith("candidates/bg/bg_cand_01.svg"))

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
            self.assertIn("待替换素材", report["content"])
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
