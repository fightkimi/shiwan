"""
本地 mock 资产生产 Provider。

它复用现有占位生成器，为每个资产生成多个候选文件。候选仍是 mock，
但文件结构、manifest 回写、选择候选流程与未来真实模型服务保持一致。
"""

import json
from pathlib import Path
from typing import Any, Dict, List

from src.asset_providers.base import AssetCandidate, AssetProvider
from src.assets_generator import (
    render_placeholder_3d_preview_svg,
    render_placeholder_glb,
    render_placeholder_svg,
)


def _safe_slug(value: Any) -> str:
    """
    生成安全文件名片段。
    """
    text = str(value or "").strip().lower()
    chars = []
    for ch in text:
        chars.append(ch if ch.isalnum() else "_")
    return "".join(chars).strip("_") or "asset"


def _variant_task(asset: Dict[str, Any], index: int) -> Dict[str, Any]:
    """
    构造传给 mock renderer 的任务对象。
    """
    task = dict(asset)
    task["asset_id"] = asset.get("asset_id")
    task["asset_role"] = asset.get("asset_role")
    task["asset_type"] = asset.get("asset_type")
    task["description"] = f"{asset.get('description') or ''} · candidate {index}".strip()
    task["style_hint"] = asset.get("style_hint") or "production candidate mock"
    return task


class LocalMockAssetProvider(AssetProvider):
    """
    本地 mock 候选生成器。
    """

    name = "local_mock"

    def generate_candidates(
        self,
        *,
        asset: Dict[str, Any],
        assets_dir: Path,
        count: int = 3,
    ) -> List[AssetCandidate]:
        asset_id = str(asset.get("asset_id") or "ASSET")
        asset_type = str(asset.get("asset_type") or "")
        slug = _safe_slug(asset_id)
        target_dir = assets_dir / "candidates" / slug
        target_dir.mkdir(parents=True, exist_ok=True)

        candidates: List[AssetCandidate] = []
        is_3d = asset_type.startswith("3d_") or asset_type == "3d_model"
        for index in range(1, max(1, count) + 1):
            candidate_id = f"{slug}_cand_{index:02d}"
            task = _variant_task(asset, index)

            if is_3d:
                output_path = target_dir / f"{candidate_id}.glb"
                preview_path = target_dir / f"{candidate_id}_preview.svg"
                output_path.write_bytes(render_placeholder_glb(task))
                preview_path.write_text(render_placeholder_3d_preview_svg(task), encoding="utf-8")
                preview_rel = str(preview_path.relative_to(assets_dir))
            else:
                output_path = target_dir / f"{candidate_id}.svg"
                output_path.write_text(render_placeholder_svg(task), encoding="utf-8")
                preview_rel = str(output_path.relative_to(assets_dir))

            metadata_path = target_dir / f"{candidate_id}.json"
            metadata = {
                "candidate_id": candidate_id,
                "asset_id": asset_id,
                "provider": self.name,
                "source_status": asset.get("status"),
                "variant_index": index,
            }
            metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
            candidates.append(
                AssetCandidate(
                    candidate_id=candidate_id,
                    asset_id=asset_id,
                    provider=self.name,
                    output_file=str(output_path.relative_to(assets_dir)),
                    preview_file=preview_rel,
                    status="candidate_ready",
                    description=f"本地 mock 候选 {index}",
                    metadata=metadata,
                )
            )

        return candidates
