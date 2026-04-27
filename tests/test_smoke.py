# 冒烟测试：验证项目骨架、配置文件、prompt 文件齐全，
# 以及最近一次运行（如果有）的产出文件非空。
#
# 用法：
#   python -m tests.test_smoke              # 跑基础结构检查
#   python -m tests.test_smoke --last-run   # 附加检查最近一次 outputs/ 下的产出

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 项目骨架必须存在的文件（相对项目根目录）
REQUIRED_FILES = [
    # 配置
    ".env",
    ".env.example",
    "requirements.txt",
    "config/cases_library.yaml",
    "config/creative_library.yaml",
    "config/llm_providers.yaml",   # Stage B1 新增
    # Prompt
    "prompts/creative_director.md",
    "prompts/spec_writer.md",
    "prompts/preview_designer.md",
    # 代码
    "src/__init__.py",
    "src/main.py",
    "src/assets_library.py",
    "src/presets_library.py",
    "src/llm_client.py",
    "src/creative_agent.py",
    "src/creative_library.py",
    "src/creative_context_builder.py",
    "src/asset_plan_builder.py",
    "src/assets_pipeline.py",
    "src/assets_build.py",
    "src/assets_generator.py",
    "src/assets_generate.py",
    "src/playable_pipeline.py",
    "src/playable_build.py",
    "src/workbench_server.py",
    "src/workbench_static/index.html",
    "src/spec_agent.py",
    "src/preview_agent.py",
    "src/utils.py",
    # LLM Provider 抽象层（Stage B1 新增）
    "src/llm_providers/__init__.py",
    "src/llm_providers/base.py",
    "src/llm_providers/registry.py",
    "src/llm_providers/minimax.py",
    "src/llm_providers/doubao.py",
    # 示例输入
    "inputs/example_slg.yaml",
    "inputs/example_quiz_assets.yaml",
    "assets_library/example_quiz/manifest.yaml",
    "presets/manifest.yaml",
    "presets/audio/sfx_ui_confirm.mp3",
    "presets/audio/bgm_soft_mystic_loop.mp3",
    "presets/fonts/font_ui_base.woff2",
    "presets/images/img_cta_glow.png",
    # TPL_QUIZ_HTML 模板（Stage B2 新增）
    "templates/TPL_QUIZ_HTML/manifest.yaml",
    "templates/TPL_QUIZ_HTML/skeleton/index.html.j2",
    "templates/TPL_QUIZ_HTML/fixtures/sample_slots.json",
    # TPL_DRAG 模板（Stage B3 新增）
    "templates/TPL_DRAG/manifest.yaml",
    "templates/TPL_DRAG/skeleton/index.html.j2",
    "templates/TPL_DRAG/fixtures/sample_slots.json",
    # TPL_3D_ISO_FARM 模板（3D 方向 MVP 新增）
    "templates/TPL_3D_ISO_FARM/manifest.yaml",
    "templates/TPL_3D_ISO_FARM/skeleton/index.html.j2",
    "templates/TPL_3D_ISO_FARM/fixtures/sample_slots.json",
    # 代码生成管线（Stage B2 新增）
    "src/builders/__init__.py",
    "src/builders/template_picker.py",
    "src/builders/param_injector.py",
    "src/builders/html_packer.py",
    "src/builders/pipeline.py",
    "src/builders/slot_filler.py",
    "src/builders/asset_injector.py",
    "src/build.py",
    "prompts/slot_filler_quiz.md",
    "prompts/slot_filler_drag.md",
    "prompts/slot_filler_3d_iso_farm.md",
    "tests/test_3d_iso_farm_template_pipeline.py",
    "tests/test_asset_plan_builder.py",
    "tests/test_asset_injector.py",
    "tests/test_doubao_provider.py",
    "tests/test_build_assets_integration.py",
    "tests/test_playable_pipeline.py",
    "tests/test_workbench_server.py",
    "tests/test_assets_generation_queue.py",
    "tests/test_assets_generator.py",
    "tests/test_assets_pipeline.py",
    "tests/test_assets_library.py",
    "tests/test_creative_library.py",
    "tests/test_creative_context_builder.py",
    "tests/test_spec_agent_asset_context.py",
    "tests/test_spec_agent_split.py",
]

# 最近一次运行应该产出的文件名
EXPECTED_RUN_OUTPUTS = [
    "input_snapshot.yaml",
    "creative_proposals.md",
    "creative_proposals.yaml",
    "playable_config.json",  # 机器可读配置（PRD 模块 ② Part B，2026-04-20 新增）
]

# 可选产出：存在时校验非空，不存在不报错（--no-preview 时会跳过 preview.html）
OPTIONAL_RUN_OUTPUTS = [
    "preview.html",
    "asset_plan.yaml",
]

# 设计文档文件名形如 playable_spec_P001.md，用 glob 判断存在


def _check_required_files():
    """
    检查项目骨架必需文件是否都存在且非空。返回 (通过数, 失败列表)。
    """
    failures = []
    passes = 0
    # __init__.py 允许为空，其它文件要求非空
    empty_ok = {"src/__init__.py"}
    for rel in REQUIRED_FILES:
        p = ROOT / rel
        if not p.exists():
            failures.append(f"❌ 缺失文件：{rel}")
        elif p.is_file() and p.stat().st_size == 0 and rel not in empty_ok:
            failures.append(f"⚠️  文件为空：{rel}")
        else:
            passes += 1
    return passes, failures


def _check_llm_provider_registry():
    """
    Stage B1：检查 LLM Provider 注册表可加载，并且每个 agent 都有绑定。
    不联网，不实例化 adapter。
    """
    failures = []
    passes = 0
    try:
        from src.llm_providers.registry import list_agents, list_providers
        providers = list_providers()
        bindings = list_agents()
        if not providers:
            failures.append("❌ llm_providers.yaml 里 providers 为空")
        else:
            passes += 1
        if not bindings:
            failures.append("❌ llm_providers.yaml 里 agent_bindings 为空")
        else:
            # 检查每个绑定的 provider 都在 providers 列表里
            for agent, prov in bindings.items():
                if prov not in providers:
                    failures.append(f"❌ agent '{agent}' 绑定了未声明的 provider '{prov}'")
            if not any(f.startswith("❌ agent") for f in failures):
                passes += 1
    except Exception as e:
        failures.append(f"❌ 加载 llm_providers 注册表失败：{e}")
    return passes, failures


def _check_dependencies():
    """
    尝试 import 关键第三方依赖。
    """
    failures = []
    passes = 0
    for mod in ["yaml", "dotenv", "openai", "jinja2"]:
        try:
            __import__(mod)
            passes += 1
        except ImportError:
            failures.append(f"❌ 缺失依赖：{mod}（请运行 pip install -r requirements.txt）")
    return passes, failures


def _find_latest_run_dir():
    """
    找到 outputs/ 下最新的时间戳目录（按名称倒序，时间戳格式 YYYYMMDD_HHMMSS）。
    """
    outputs_dir = ROOT / "outputs"
    if not outputs_dir.exists():
        return None
    # 只看形如 YYYYMMDD_HHMMSS 的子目录
    candidates = [
        d for d in outputs_dir.iterdir()
        if d.is_dir() and len(d.name) == 15 and d.name[8] == "_"
    ]
    if not candidates:
        return None
    return sorted(candidates, key=lambda p: p.name, reverse=True)[0]


def _check_latest_run():
    """
    检查最近一次运行的产出文件是否齐全且非空。
    """
    failures = []
    passes = 0

    run_dir = _find_latest_run_dir()
    if run_dir is None:
        return 0, ["⚠️  outputs/ 下没有时间戳归档目录，跳过最近一次运行检查"]

    print(f"\n🔍 检查最近一次运行：{run_dir.name}")

    for fname in EXPECTED_RUN_OUTPUTS:
        p = run_dir / fname
        if not p.exists():
            failures.append(f"❌ 缺失产出：{fname}")
        elif p.stat().st_size == 0:
            failures.append(f"⚠️  产出为空：{fname}")
        else:
            passes += 1

    # 可选产出：存在则校验非空，不存在不罚
    for fname in OPTIONAL_RUN_OUTPUTS:
        p = run_dir / fname
        if p.exists():
            if p.stat().st_size == 0:
                failures.append(f"⚠️  可选产出为空：{fname}")
            else:
                passes += 1
        else:
            print(f"   ℹ️  可选产出 {fname} 未生成（如使用了 --no-preview 则正常）")

    # spec 文件是形如 playable_spec_P001.md 的 glob
    specs = list(run_dir.glob("playable_spec_*.md"))
    if not specs:
        failures.append("❌ 缺失产出：playable_spec_*.md")
    elif any(p.stat().st_size == 0 for p in specs):
        failures.append("⚠️  某个 playable_spec_*.md 为空")
    else:
        passes += 1

    # playable_config.json 深度校验：必须合法 JSON 且包含 PRD 模块 ② Part B 定义的关键字段
    cfg_path = run_dir / "playable_config.json"
    if cfg_path.exists() and cfg_path.stat().st_size > 0:
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            required_keys = ["template_id", "params", "slots", "asset_plan", "size_budget"]
            missing = [k for k in required_keys if k not in cfg]
            if missing:
                failures.append(f"❌ playable_config.json 缺关键字段：{missing}")
            else:
                valid_tpl = {
                    "TPL_TAP",
                    "TPL_DRAG",
                    "TPL_SWIPE",
                    "TPL_DRAW",
                    "TPL_CHOICE",
                    "TPL_QUIZ_HTML",
                    "TPL_3D_ISO_FARM",
                }
                if cfg["template_id"] not in valid_tpl:
                    failures.append(f"❌ template_id 非法：{cfg['template_id']}")
                elif not isinstance(cfg.get("asset_plan"), dict) or not isinstance(cfg["asset_plan"].get("assets"), list):
                    failures.append("❌ playable_config.json 的 asset_plan 结构非法")
                else:
                    passes += 1
        except json.JSONDecodeError as e:
            failures.append(f"❌ playable_config.json 不是合法 JSON：{e}")

    return passes, failures


def run():
    parser = argparse.ArgumentParser(description="试玩广告 Agent 项目冒烟测试")
    parser.add_argument(
        "--last-run",
        action="store_true",
        help="附加检查最近一次 outputs/ 归档目录的产出完整性",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("🧪 冒烟测试：试玩广告创意生成 Agent")
    print("=" * 60)

    total_pass = 0
    total_fail = []

    # 1. 项目骨架检查
    print("\n[1] 项目骨架检查...")
    p, f = _check_required_files()
    total_pass += p
    total_fail += f
    print(f"   ✅ 通过 {p}/{len(REQUIRED_FILES)}")
    for msg in f:
        print(f"   {msg}")

    # 2. 依赖检查
    print("\n[2] 依赖检查...")
    p, f = _check_dependencies()
    total_pass += p
    total_fail += f
    print(f"   ✅ 通过 {p}/4")
    for msg in f:
        print(f"   {msg}")

    # 2.5 LLM Provider 注册表（Stage B1 新增）
    print("\n[2.5] LLM Provider 注册表检查...")
    p, f = _check_llm_provider_registry()
    total_pass += p
    total_fail += f
    print(f"   ✅ 通过 {p}/2")
    for msg in f:
        print(f"   {msg}")

    # 3. 最近一次运行（可选）
    if args.last_run:
        print("\n[3] 最近一次运行产出检查...")
        p, f = _check_latest_run()
        total_pass += p
        total_fail += f
        print(f"   ✅ 通过 {p}")
        for msg in f:
            print(f"   {msg}")

    # 总结
    print("\n" + "=" * 60)
    if total_fail:
        print(f"❌ 冒烟测试失败：{len(total_fail)} 项异常")
        print("=" * 60)
        sys.exit(1)
    else:
        print(f"🎉 冒烟测试全部通过（共 {total_pass} 项）")
        print("=" * 60)
        sys.exit(0)


if __name__ == "__main__":
    run()
