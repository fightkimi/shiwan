# 预置素材库读取（Stage B8）

from pathlib import Path
from typing import Any, Dict, Optional

import yaml


def default_presets_manifest_path() -> Path:
    """
    返回仓库内默认 presets manifest 路径。
    """
    return Path(__file__).resolve().parent.parent / "presets" / "manifest.yaml"


def load_presets_manifest(path: Optional[str] = None) -> Dict[str, Any]:
    """
    读取 presets/manifest.yaml。
    """
    manifest_path = Path(path) if path else default_presets_manifest_path()
    if not manifest_path.exists():
        return {"assets": [], "_resolved_path": str(manifest_path)}

    try:
        data = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise ValueError(f"❌ presets manifest YAML 格式错误：{manifest_path}\n{e}")

    if not isinstance(data, dict):
        raise ValueError("❌ presets manifest 顶层必须是 dict")
    assets = data.get("assets")
    if assets is None:
        data["assets"] = []
    elif not isinstance(assets, list):
        raise ValueError("❌ presets manifest 的 assets 必须是列表")

    data["_resolved_path"] = str(manifest_path.resolve())
    return data


def build_presets_index(path: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
    """
    建立按 preset id 查找的索引。
    """
    manifest = load_presets_manifest(path)
    index: Dict[str, Dict[str, Any]] = {}
    for item in manifest.get("assets", []):
        if isinstance(item, dict) and item.get("id"):
            index[item["id"]] = item
    index["_manifest_path"] = {"path": manifest.get("_resolved_path")}
    return index


if __name__ == "__main__":
    print("presets_library 是内部模块，请通过 src.assets_pipeline 调用。")
