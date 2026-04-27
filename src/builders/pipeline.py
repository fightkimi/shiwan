# 代码生成主管线：串联 4 步
#
# 调用姿势：
#     from src.builders import build_playable
#     result = build_playable(
#         config_path="outputs/20260421_141442/playable_config.json",
#         creative_yaml_path="outputs/20260421_141442/creative_proposals.yaml",  # 可选，LLM 填槽用
#         output_dir=None,             # 默认写到 config_path 同目录
#         use_fixtures=False,          # True 时走模板 fixtures/sample_slots.json，不走 LLM（调试用）
#     )

import json
from pathlib import Path
from typing import Any, Dict, Optional

from src.builders.asset_injector import load_assets_for_template
from src.builders.html_packer import pack_html
from src.builders.param_injector import inject_params, merge_params_with_defaults
from src.builders.template_picker import pick_template


def build_playable(
    config_path,
    creative_yaml_path: Optional[str] = None,
    output_dir: Optional[str] = None,
    use_fixtures: bool = False,
    slots_override: Optional[Dict[str, Any]] = None,
    assets_manifest_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    从 playable_config.json 出发，产出单文件 playable.html。

    参数：
        config_path: 阶段 A 产出的 playable_config.json 路径
        creative_yaml_path: 创意方案 YAML（LLM 填槽的输入之一），可选
        output_dir: 输出目录；None 时写到 config_path 同目录
        use_fixtures: 跳过 LLM，直接用模板的 fixtures/sample_slots.json（调试/回归用）
        slots_override: 外部直接传 slots（比 use_fixtures 更灵活），优先级最高
        assets_manifest_path: assets/manifest.json 路径；None 时自动找 config 同目录 assets/manifest.json

    返回：
        {
          "template_id": ...,
          "html_path": Path(...),
          "size_kb": ...,
          "slots_source": "fixtures" | "override" | "llm",
        }
    """
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"❌ config 文件不存在：{config_path}")

    with open(config_path, encoding="utf-8") as f:
        config = json.load(f)

    template_id = config.get("template_id")
    if not template_id:
        raise ValueError(f"❌ config 中缺少 template_id：{config_path}")

    # === Step 1: template_picker ===
    tpl_info = pick_template(template_id)
    manifest = tpl_info["manifest"]

    # === Step 2: slots 来源（fixtures / override / LLM） ===
    slots_source = None
    slots: Optional[Dict[str, Any]] = None

    if slots_override is not None:
        slots = slots_override
        slots_source = "override"
    elif use_fixtures:
        if not tpl_info["fixtures_path"]:
            raise FileNotFoundError(
                f"❌ 模板 {template_id} 未提供 fixtures，无法 use_fixtures=True"
            )
        with open(tpl_info["fixtures_path"], encoding="utf-8") as f:
            slots = json.load(f)
        slots_source = "fixtures"
    else:
        # LLM 填槽路径（Stage B2 任务 3 落地）
        from src.builders.slot_filler import fill_slots  # 延迟 import，避免无 key 环境下任务 2 仍可跑
        slots = fill_slots(
            template_info=tpl_info,
            config=config,
            creative_yaml_path=creative_yaml_path,
        )
        slots_source = "llm"

    # === Step 3: param_injector ===
    params = merge_params_with_defaults(
        manifest.get("params", {}),
        config.get("params", {}),   # playable_config.json 里可能也有 params
    )
    if assets_manifest_path is None:
        default_assets_manifest = config_path.parent / "assets" / "manifest.json"
        if default_assets_manifest.exists():
            assets_manifest_path = str(default_assets_manifest)
    assets = load_assets_for_template(assets_manifest_path)
    html = inject_params(tpl_info["entry_template"], slots, params, assets=assets)

    # === Step 4: html_packer ===
    target_dir = Path(output_dir) if output_dir else config_path.parent
    pack_result = pack_html(html, target_dir, manifest)

    return {
        "template_id": template_id,
        "html_path": pack_result["path"],
        "size_kb": pack_result["size_kb"],
        "limit_kb": pack_result["limit_kb"],
        "slots_source": slots_source,
        "assets_manifest_path": assets.get("manifest_path"),
        "assets_summary": assets.get("summary", {}),
    }
