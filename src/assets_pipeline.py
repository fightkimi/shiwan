# 素材阶段主管线（Stage B7）
#
# 输入：
#   - playable_config.json（含 asset_plan）
#   - assets_context.yaml（可选，默认尝试在同目录自动发现）
#
# 输出：
#   - assets/manifest.json
#   - assets/prepare_report.json
#   - 命中的 reuse 文件会被复制到 assets/ 子目录

import json
import shutil
from pathlib import Path
from typing import Any, Dict, Optional

from src.asset_plan_builder import ensure_asset_plan
from src.assets_library import load_assets_manifest
from src.presets_library import build_presets_index
from src.utils import load_yaml


def _subdir_for_asset_type(asset_type: str) -> str:
    """
    把 asset_type 映射到输出目录。
    """
    text = str(asset_type or "").lower()
    if text in ("2d_image", "ui_element"):
        return "images"
    if text in ("sfx", "bgm"):
        return "audio"
    if text == "font":
        return "fonts"
    if text == "particle_fx":
        return "fx"
    if text.startswith("3d_"):
        return "models"
    return "misc"


def _default_extension(asset_type: str) -> str:
    """
    为待生成/待预置素材给一个默认扩展名。
    """
    text = str(asset_type or "").lower()
    if text in ("2d_image", "ui_element"):
        return ".webp"
    if text in ("sfx", "bgm"):
        return ".mp3"
    if text == "font":
        return ".woff2"
    if text == "particle_fx":
        return ".json"
    if text.startswith("3d_"):
        return ".glb"
    return ".bin"


def _safe_slug(value: str) -> str:
    """
    把 asset_id 转成适合文件名的 slug。
    """
    text = str(value or "").strip().lower()
    chars = []
    for ch in text:
        if ch.isalnum():
            chars.append(ch)
        else:
            chars.append("_")
    slug = "".join(chars).strip("_")
    return slug or "asset"


def _build_assets_index(assets_context_path: Optional[str]) -> Dict[str, Dict[str, Any]]:
    """
    从 assets_context.yaml 找回完整 manifest，并建立按 id 查找的索引。
    """
    if not assets_context_path:
        return {}

    path = Path(assets_context_path)
    if not path.exists():
        return {}

    assets_context = load_yaml(path)
    if not isinstance(assets_context, dict) or not assets_context.get("enabled"):
        return {}

    source_path = assets_context.get("source_path")
    if not source_path:
        return {}

    try:
        manifest = load_assets_manifest(str(source_path))
    except FileNotFoundError:
        return {}
    index = {}
    for item in manifest.get("assets", []):
        if isinstance(item, dict) and item.get("id"):
            index[item["id"]] = item
    index["_manifest_path"] = {"path": manifest.get("_resolved_path")}
    return index


def _load_input_snapshot(input_snapshot_path: Optional[str]) -> Dict[str, Any]:
    """
    读取 input_snapshot.yaml；不存在时返回空 dict。
    """
    if not input_snapshot_path:
        return {}
    path = Path(input_snapshot_path)
    if not path.exists():
        return {}
    data = load_yaml(path)
    return data if isinstance(data, dict) else {}


def _build_generation_prompt(
    *,
    kind: str,
    asset_type: str,
    description: str,
    style_hint: Optional[str],
    brand_colors: Any,
    size_tier: Optional[str],
) -> str:
    """
    为后续生成器生成统一 prompt scaffold。
    """
    style_part = style_hint or "match project style"
    color_part = ", ".join(str(x) for x in (brand_colors or [])) or "follow project brand colors"
    size_part = size_tier or "unknown_size_tier"
    return (
        f"Generate a {asset_type} asset for a playable ad. "
        f"Kind={kind}. "
        f"Description={description or 'no description provided'}. "
        f"Style hint={style_part}. "
        f"Brand colors={color_part}. "
        f"Target size tier={size_part}. "
        "Output should be production-friendly and consistent with the rest of the asset set."
    )


def _preset_match_score(asset: Dict[str, Any], preset: Dict[str, Any]) -> int:
    """
    给一个资产和预设素材打匹配分。

    目标不是做复杂推荐，而是在 LLM 忘记填 asset_ref 时给出一个稳定兜底：
    - 类型一致是硬前提
    - asset_id / role / description 命中 preset tags 或 description 时加分
    """
    asset_type = str(asset.get("asset_type") or "").lower()
    preset_type = str(preset.get("type") or "").lower()
    if asset_type != preset_type:
        return -1

    haystack = " ".join(
        str(value or "").lower()
        for value in (
            asset.get("asset_id"),
            asset.get("asset_role"),
            asset.get("description"),
        )
    )
    preset_text = " ".join(
        [
            str(preset.get("id") or "").lower(),
            str(preset.get("description") or "").lower(),
            " ".join(str(tag).lower() for tag in preset.get("tags", []) or []),
        ]
    )

    score = 10
    for token in ("drag", "drop", "confirm", "click", "success", "ui", "cta", "loop", "ambient", "mystic"):
        if token in haystack and token in preset_text:
            score += 4
    for token in asset_type.split("_"):
        if token and token in preset_text:
            score += 1
    return score


def _auto_match_preset(asset: Dict[str, Any], presets_index: Dict[str, Dict[str, Any]]) -> Optional[str]:
    """
    source=preset 但没有 asset_ref 时自动选择一个最接近的预设 id。
    """
    best_ref = None
    best_score = -1
    for preset_id, preset in presets_index.items():
        if preset_id == "_manifest_path" or not isinstance(preset, dict):
            continue
        score = _preset_match_score(asset, preset)
        if score > best_score:
            best_score = score
            best_ref = preset_id
    return best_ref if best_score >= 10 else None


def prepare_assets(
    config_path: str,
    *,
    assets_context_path: Optional[str] = None,
    presets_manifest_path: Optional[str] = None,
    input_snapshot_path: Optional[str] = None,
    output_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """
    从 playable_config.json 出发，准备素材阶段输出。

    行为：
    - 读取并补齐 asset_plan
    - 命中 reuse 且源文件存在时复制
    - 其它来源先记为 pending
    """
    cfg_path = Path(config_path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"❌ 找不到 playable_config.json：{cfg_path}")

    with cfg_path.open(encoding="utf-8") as f:
        config = json.load(f)
    config, _ = ensure_asset_plan(config)

    if assets_context_path is None:
        default_assets_context = cfg_path.parent / "assets_context.yaml"
        if default_assets_context.exists():
            assets_context_path = str(default_assets_context)
    if input_snapshot_path is None:
        default_input_snapshot = cfg_path.parent / "input_snapshot.yaml"
        if default_input_snapshot.exists():
            input_snapshot_path = str(default_input_snapshot)

    assets_index = _build_assets_index(assets_context_path)
    manifest_source_path = assets_index.get("_manifest_path", {}).get("path")
    manifest_dir = Path(manifest_source_path).parent if manifest_source_path else None
    presets_index = build_presets_index(presets_manifest_path)
    presets_source_path = presets_index.get("_manifest_path", {}).get("path")
    presets_dir = Path(presets_source_path).parent if presets_source_path else None
    assets_context = load_yaml(assets_context_path) if assets_context_path and Path(assets_context_path).exists() else {}
    input_snapshot = _load_input_snapshot(input_snapshot_path)
    style_hint = None
    if isinstance(assets_context, dict):
        style_hint = assets_context.get("style_hint")
    if not style_hint:
        style_hint = input_snapshot.get("style_preference")
    brand_colors = input_snapshot.get("brand_colors", [])
    size_tier = input_snapshot.get("size_tier")

    target_dir = Path(output_dir) if output_dir else (cfg_path.parent / "assets")
    target_dir.mkdir(parents=True, exist_ok=True)

    manifest_entries = []
    status_counts: Dict[str, int] = {}
    copied_files = []
    pending_assets = []
    unresolved_assets = []
    actual_total_kb = 0.0
    generation_tasks = []
    task_kind_counts: Dict[str, int] = {}
    task_seq = 1

    for asset in config.get("asset_plan", {}).get("assets", []):
        asset_id = asset.get("asset_id")
        asset_role = asset.get("asset_role")
        asset_type = asset.get("asset_type")
        source = asset.get("source")
        asset_ref = asset.get("asset_ref")
        subdir = _subdir_for_asset_type(asset_type)
        (target_dir / subdir).mkdir(parents=True, exist_ok=True)

        output_rel = None
        source_file = None
        size_kb = None

        if source == "reuse":
            if not asset_ref:
                status = "missing_asset_ref"
            else:
                manifest_item = assets_index.get(asset_ref)
                if not manifest_item:
                    status = "missing_asset_ref"
                else:
                    manifest_file = manifest_item.get("file")
                    if not manifest_file or not manifest_dir:
                        status = "missing_source_file"
                    else:
                        candidate = (manifest_dir / manifest_file).resolve()
                        source_file = str(candidate)
                        output_name = candidate.name
                        output_rel = f"{subdir}/{output_name}"
                        if candidate.exists():
                            dst = target_dir / output_rel
                            dst.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(candidate, dst)
                            size_kb = round(dst.stat().st_size / 1024, 2)
                            actual_total_kb += size_kb
                            copied_files.append(output_rel)
                            status = "resolved_reuse"
                        else:
                            status = "missing_source_file"
        elif source == "generate_2d":
            ext = _default_extension(asset_type)
            output_rel = f"{subdir}/{_safe_slug(asset_id)}{ext}"
            status = "pending_generate_2d"
        elif source == "generate_3d":
            ext = _default_extension(asset_type)
            output_rel = f"{subdir}/{_safe_slug(asset_id)}{ext}"
            status = "pending_generate_3d"
        elif source == "preset":
            if not asset_ref:
                asset_ref = _auto_match_preset(asset, presets_index)
                if not asset_ref:
                    ext = _default_extension(asset_type)
                    output_rel = f"{subdir}/{_safe_slug(asset_id)}{ext}"
                    status = "missing_preset_ref"
                    preset_item = None
                else:
                    preset_item = presets_index.get(asset_ref)
            else:
                preset_item = presets_index.get(asset_ref)
                if not preset_item:
                    auto_asset_ref = _auto_match_preset(asset, presets_index)
                    if auto_asset_ref:
                        asset_ref = auto_asset_ref
                        preset_item = presets_index.get(asset_ref)

            if asset_ref:
                if not preset_item:
                    status = "missing_preset_ref"
                else:
                    preset_file = preset_item.get("file")
                    if not preset_file or not presets_dir:
                        status = "missing_preset_file"
                    else:
                        candidate = (presets_dir / preset_file).resolve()
                        source_file = str(candidate)
                        output_name = candidate.name
                        output_rel = f"{subdir}/{output_name}"
                        if candidate.exists():
                            dst = target_dir / output_rel
                            dst.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(candidate, dst)
                            size_kb = round(dst.stat().st_size / 1024, 2)
                            actual_total_kb += size_kb
                            copied_files.append(output_rel)
                            status = "resolved_preset"
                        else:
                            status = "missing_preset_file"
        else:
            ext = _default_extension(asset_type)
            output_rel = f"{subdir}/{_safe_slug(asset_id)}{ext}"
            status = "pending_unknown_source"

        entry = {
            "asset_id": asset_id,
            "asset_role": asset_role,
            "asset_type": asset_type,
            "source": source,
            "status": status,
            "asset_ref": asset_ref,
            "source_file": source_file,
            "output_file": output_rel,
            "description": asset.get("description"),
            "estimated_size_kb": asset.get("estimated_size_kb"),
            "actual_size_kb": size_kb,
        }
        manifest_entries.append(entry)
        status_counts[status] = status_counts.get(status, 0) + 1

        if status.startswith("pending_"):
            pending_assets.append(entry["asset_id"])
        if status.startswith("missing_"):
            unresolved_assets.append(entry["asset_id"])
        if status in ("pending_generate_2d", "pending_generate_3d"):
            kind = "generate_2d" if status == "pending_generate_2d" else "generate_3d"
            generation_tasks.append(
                {
                    "task_id": f"GEN_{task_seq:03d}",
                    "asset_id": asset_id,
                    "kind": kind,
                    "asset_type": asset_type,
                    "asset_role": asset_role,
                    "target_file": output_rel,
                    "description": asset.get("description"),
                    "style_hint": style_hint,
                    "brand_colors": brand_colors,
                    "size_tier": size_tier,
                    "prompt_text": _build_generation_prompt(
                        kind=kind,
                        asset_type=str(asset_type or ""),
                        description=str(asset.get("description") or ""),
                        style_hint=style_hint,
                        brand_colors=brand_colors,
                        size_tier=size_tier,
                    ),
                    "status": "queued",
                }
            )
            task_kind_counts[kind] = task_kind_counts.get(kind, 0) + 1
            task_seq += 1

    manifest_data = {
        "version": "1.0",
        "config_source": str(cfg_path.resolve()),
        "assets_context_source": str(Path(assets_context_path).resolve()) if assets_context_path else None,
        "presets_manifest_source": str(Path(presets_source_path).resolve()) if presets_source_path else None,
        "input_snapshot_source": str(Path(input_snapshot_path).resolve()) if input_snapshot_path else None,
        "summary": {
            "total_assets": len(manifest_entries),
            "status_counts": status_counts,
            "copied_files": len(copied_files),
            "actual_total_kb": round(actual_total_kb, 2),
        },
        "assets": manifest_entries,
    }
    report_data = {
        "copied_files": copied_files,
        "pending_assets": pending_assets,
        "unresolved_assets": unresolved_assets,
    }
    generation_tasks_data = {
        "version": "1.0",
        "summary": {
            "total_tasks": len(generation_tasks),
            "by_kind": task_kind_counts,
        },
        "tasks": generation_tasks,
    }

    manifest_path = target_dir / "manifest.json"
    report_path = target_dir / "prepare_report.json"
    generation_tasks_path = target_dir / "generation_tasks.json"
    manifest_path.write_text(
        json.dumps(manifest_data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    report_path.write_text(
        json.dumps(report_data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    generation_tasks_path.write_text(
        json.dumps(generation_tasks_data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return {
        "assets_dir": target_dir,
        "manifest_path": manifest_path,
        "report_path": report_path,
        "generation_tasks_path": generation_tasks_path,
        "summary": manifest_data["summary"],
        "generation_tasks_summary": generation_tasks_data["summary"],
    }


if __name__ == "__main__":
    print("assets_pipeline 是内部模块，请通过 src.assets_build 调用。")
