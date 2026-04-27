# assets_library 轻量读取与摘要（Stage B6）
#
# 目标：
#   1. 从 product_brief.assets_library 解析 manifest.yaml
#   2. 把较大的资产库收敛成适合注入 LLM 的 assets_context
#   3. 不在本阶段做重型校验，只做最小结构和路径解析

from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


def resolve_assets_library_path(path_str: str, base_dir: Optional[Path] = None) -> Path:
    """
    解析 assets_library 路径。

    规则：
    - 绝对路径：直接使用
    - 相对路径：相对 input_brief 所在目录解析
    """
    raw = Path(str(path_str))
    if raw.is_absolute():
        return raw
    base = Path(base_dir) if base_dir is not None else Path.cwd()
    return (base / raw).resolve()


def load_assets_manifest(path_str: str, base_dir: Optional[Path] = None) -> Dict[str, Any]:
    """
    读取并解析 assets_library manifest.yaml。
    """
    manifest_path = resolve_assets_library_path(path_str, base_dir=base_dir)
    if not manifest_path.exists():
        raise FileNotFoundError(f"❌ 找不到 assets_library manifest：{manifest_path}")

    try:
        data = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise ValueError(f"❌ assets_library manifest YAML 格式错误：{manifest_path}\n{e}")

    if not isinstance(data, dict):
        raise ValueError("❌ assets_library manifest 顶层必须是 dict")
    assets = data.get("assets")
    if assets is None:
        data["assets"] = []
    elif not isinstance(assets, list):
        raise ValueError("❌ assets_library manifest 的 assets 必须是列表")

    data["_resolved_path"] = str(manifest_path)
    return data


def _clean_asset_item(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    保留注入 LLM 最有价值的字段，避免整份 manifest 过长。
    """
    return {
        "id": item.get("id"),
        "type": item.get("type"),
        "description": item.get("description"),
        "size_kb": item.get("size_kb"),
        "rights": item.get("rights"),
        "tags": item.get("tags", []),
    }


def build_assets_context(manifest: Optional[Dict[str, Any]], *, max_items: int = 8) -> Dict[str, Any]:
    """
    从原始 manifest 构建适合 LLM 的 assets_context。
    """
    if not manifest:
        return {
            "enabled": False,
            "source_path": None,
            "project": None,
            "style_hint": None,
            "summary": {
                "total_assets": 0,
                "by_type": {},
                "reusable_asset_ids": [],
            },
            "items": [],
        }

    assets = manifest.get("assets", []) or []
    by_type: Dict[str, int] = {}
    reusable_asset_ids: List[str] = []
    cleaned_items: List[Dict[str, Any]] = []

    for item in assets:
        if not isinstance(item, dict):
            continue
        asset_type = str(item.get("type") or "unknown")
        by_type[asset_type] = by_type.get(asset_type, 0) + 1
        if item.get("id"):
            reusable_asset_ids.append(item["id"])
        if len(cleaned_items) < max_items:
            cleaned_items.append(_clean_asset_item(item))

    return {
        "enabled": True,
        "source_path": manifest.get("_resolved_path"),
        "project": manifest.get("project"),
        "style_hint": manifest.get("style_hint"),
        "summary": {
            "total_assets": len(reusable_asset_ids),
            "by_type": by_type,
            "reusable_asset_ids": reusable_asset_ids[:20],
        },
        "items": cleaned_items,
    }


def load_assets_context(path_str: Optional[str], base_dir: Optional[Path] = None) -> Dict[str, Any]:
    """
    一步到位：从路径读取并构建 assets_context。
    """
    if not path_str:
        return build_assets_context(None)
    manifest = load_assets_manifest(path_str, base_dir=base_dir)
    return build_assets_context(manifest)


if __name__ == "__main__":
    print("assets_library 是内部模块，请通过 src.main 调用。")
