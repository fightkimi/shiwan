# 一键 playable 构建主管线（Stage B12）
#
# 串联顺序：
#   1. assets_build      asset_plan -> assets/manifest.json + generation_tasks.json
#   2. assets_generate   generation_tasks.json -> SVG 占位素材 + manifest 回写
#   3. build             playable_config.json + assets/manifest.json -> playable.html

import json
from pathlib import Path
from typing import Any, Dict, Optional

from src.assets_generator import generate_placeholder_assets
from src.assets_pipeline import prepare_assets
from src.builders import build_playable


def _load_manifest_summary(manifest_path: Path) -> Dict[str, Any]:
    """
    读取生成后的 manifest summary，用于 CLI 展示最终素材状态。
    """
    if not manifest_path.exists():
        return {}
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    summary = data.get("summary", {})
    return summary if isinstance(summary, dict) else {}


def build_full_playable(
    config_path: str,
    *,
    creative_yaml_path: Optional[str] = None,
    output_dir: Optional[str] = None,
    assets_context_path: Optional[str] = None,
    presets_manifest_path: Optional[str] = None,
    input_snapshot_path: Optional[str] = None,
    use_fixtures: bool = False,
) -> Dict[str, Any]:
    """
    一键完成素材准备、占位生成和 HTML 构建。

    参数：
        config_path: playable_config.json 路径
        creative_yaml_path: 创意 YAML；use_fixtures=False 时可用于 LLM 填槽
        output_dir: 输出目录；None 时写到 config 同目录
        assets_context_path: assets_context.yaml 路径，可选
        presets_manifest_path: presets/manifest.yaml 路径，可选
        input_snapshot_path: input_snapshot.yaml 路径，可选
        use_fixtures: True 时跳过 LLM 填槽，使用模板 fixtures

    返回：
        {
          "assets": prepare_assets 的结果,
          "generation": generate_placeholder_assets 的结果,
          "build": build_playable 的结果,
        }
    """
    cfg_path = Path(config_path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"❌ 找不到 playable_config.json：{cfg_path}")

    target_dir = Path(output_dir) if output_dir else cfg_path.parent
    target_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = target_dir / "assets"

    assets_result = prepare_assets(
        str(cfg_path),
        assets_context_path=assets_context_path,
        presets_manifest_path=presets_manifest_path,
        input_snapshot_path=input_snapshot_path,
        output_dir=str(assets_dir),
    )

    generation_result = generate_placeholder_assets(
        str(assets_result["generation_tasks_path"]),
        manifest_path=str(assets_result["manifest_path"]),
    )
    final_assets_summary = _load_manifest_summary(Path(assets_result["manifest_path"]))

    build_result = build_playable(
        config_path=str(cfg_path),
        creative_yaml_path=creative_yaml_path,
        output_dir=str(target_dir),
        use_fixtures=use_fixtures,
        assets_manifest_path=str(assets_result["manifest_path"]),
    )

    return {
        "output_dir": target_dir,
        "assets": assets_result,
        "final_assets_summary": final_assets_summary,
        "generation": generation_result,
        "build": build_result,
    }


if __name__ == "__main__":
    print("playable_pipeline 是内部模块，请通过 src.playable_build 调用。")
