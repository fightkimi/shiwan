"""
资产生产与候选选择模块（Stage C）。

职责：
- 为 manifest 中的某个资产生成候选。
- 从候选中选择一个，回写 manifest，替换当前 mock 资产。
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.asset_providers import get_asset_provider, list_asset_providers


def _load_json(path: Path) -> Dict[str, Any]:
    """
    读取 JSON 文件。
    """
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: Dict[str, Any]) -> None:
    """
    写 JSON 文件。
    """
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _find_asset(manifest: Dict[str, Any], asset_id: str) -> Dict[str, Any]:
    """
    在 manifest 中查找资产。
    """
    for item in manifest.get("assets", []):
        if str(item.get("asset_id")) == str(asset_id):
            return item
    raise KeyError(f"找不到资产：{asset_id}")


def _refresh_summary(manifest: Dict[str, Any]) -> None:
    """
    刷新 manifest summary。
    """
    status_counts: Dict[str, int] = {}
    actual_total_kb = 0.0
    copied_or_generated = 0
    for item in manifest.get("assets", []):
        status = item.get("status") or "unknown"
        status_counts[status] = status_counts.get(status, 0) + 1
        size = item.get("actual_size_kb")
        if isinstance(size, (int, float)):
            actual_total_kb += float(size)
        if status in (
            "resolved_reuse",
            "resolved_preset",
            "generated_placeholder_2d",
            "generated_placeholder_3d",
            "selected_candidate",
        ):
            copied_or_generated += 1
    summary = manifest.setdefault("summary", {})
    summary["status_counts"] = status_counts
    summary["actual_total_kb"] = round(actual_total_kb, 2)
    summary["copied_or_generated_files"] = copied_or_generated


def generate_candidates_for_asset(
    manifest_path: str,
    asset_id: str,
    *,
    provider_name: str = "local_mock",
    count: int = 3,
) -> Dict[str, Any]:
    """
    为指定资产生成候选，并写回 manifest.candidates。
    """
    path = Path(manifest_path)
    if not path.exists():
        raise FileNotFoundError(f"找不到素材清单：{path}")

    manifest = _load_json(path)
    asset = _find_asset(manifest, asset_id)
    provider = get_asset_provider(provider_name)
    assets_dir = path.parent
    candidates = provider.generate_candidates(asset=asset, assets_dir=assets_dir, count=count)
    candidate_dicts = [
        {
            "candidate_id": item.candidate_id,
            "provider": item.provider,
            "output_file": item.output_file,
            "preview_file": item.preview_file,
            "status": item.status,
            "description": item.description,
            "metadata": item.metadata,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        for item in candidates
    ]
    asset.setdefault("candidates", [])
    asset["candidates"] = candidate_dicts + asset["candidates"]
    asset["candidate_provider"] = provider_name
    _write_json(path, manifest)
    return {
        "manifest_path": path,
        "asset_id": asset_id,
        "provider": provider_name,
        "candidates": candidate_dicts,
    }


def _candidate_output_target(asset: Dict[str, Any], candidate: Dict[str, Any]) -> str:
    """
    选择候选后写入 manifest.output_file 的路径。

    当前直接引用 candidates 下的文件，不复制到 images/models 主目录；
    后续如果要导出正式包，可以再增加 promote copy 策略。
    """
    return str(candidate.get("output_file") or asset.get("output_file") or "")


def select_candidate_for_asset(
    manifest_path: str,
    asset_id: str,
    candidate_id: str,
) -> Dict[str, Any]:
    """
    选择候选并写回 manifest。
    """
    path = Path(manifest_path)
    if not path.exists():
        raise FileNotFoundError(f"找不到素材清单：{path}")

    manifest = _load_json(path)
    asset = _find_asset(manifest, asset_id)
    candidates: List[Dict[str, Any]] = asset.get("candidates") or []
    candidate = next((item for item in candidates if item.get("candidate_id") == candidate_id), None)
    if not candidate:
        raise KeyError(f"找不到候选：{candidate_id}")

    assets_dir = path.parent
    output_file = _candidate_output_target(asset, candidate)
    output_path = assets_dir / output_file
    if not output_path.exists():
        raise FileNotFoundError(f"候选文件不存在：{output_file}")

    preview_file = candidate.get("preview_file")
    preview_path = assets_dir / preview_file if preview_file else None
    asset["status"] = "selected_candidate"
    asset["source"] = "candidate"
    asset["selected_candidate_id"] = candidate_id
    asset["selected_provider"] = candidate.get("provider")
    asset["output_file"] = output_file
    asset["preview_file"] = preview_file if preview_path and preview_path.exists() else None
    asset["actual_size_kb"] = round(output_path.stat().st_size / 1024, 2)
    asset["generated_by"] = candidate.get("provider")
    asset["selected_at"] = datetime.now().isoformat(timespec="seconds")
    _refresh_summary(manifest)
    _write_json(path, manifest)
    return {
        "manifest_path": path,
        "asset_id": asset_id,
        "candidate_id": candidate_id,
        "output_file": output_file,
        "preview_file": asset.get("preview_file"),
    }


def available_asset_providers() -> List[str]:
    """
    返回可用 provider。
    """
    return list_asset_providers()
