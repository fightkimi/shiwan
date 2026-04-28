"""
资产生产与候选选择模块（Stage C）。

职责：
- 为 manifest 中的某个资产生成候选。
- 从候选中选择一个，回写 manifest，替换当前 mock 资产。
"""

import base64
import binascii
import json
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.asset_providers import get_asset_provider, list_asset_providers


MAX_UPLOAD_BYTES = 20 * 1024 * 1024
OPTIMIZE_IMAGE_THRESHOLD_BYTES = 900 * 1024
MAX_CANDIDATE_IMAGE_BYTES = 1200 * 1024
ALLOWED_UPLOAD_EXTENSIONS = {
    ".svg",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".mp3",
    ".wav",
    ".ogg",
    ".glb",
    ".gltf",
    ".json",
}
PREVIEWABLE_IMAGE_EXTENSIONS = {".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif"}
OPTIMIZABLE_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}
IMAGE_CANDIDATE_EXTENSIONS = {".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif"}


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
            "uploaded_asset",
        ):
            copied_or_generated += 1
    summary = manifest.setdefault("summary", {})
    summary["status_counts"] = status_counts
    summary["actual_total_kb"] = round(actual_total_kb, 2)
    summary["copied_or_generated_files"] = copied_or_generated


def _candidate_quality(output_path: Path) -> Dict[str, Any]:
    """
    给候选素材做基础交付检查。

    这里不判断“好不好看”，只判断是否具备进入试玩页面的基本条件。
    """
    if not output_path.exists():
        return {
            "quality_status": "missing",
            "quality_label": "文件缺失",
            "quality_notes": ["候选文件不存在"],
            "size_kb": None,
        }

    size_bytes = output_path.stat().st_size
    suffix = output_path.suffix.lower()
    notes: List[str] = []
    if suffix in IMAGE_CANDIDATE_EXTENSIONS and size_bytes > MAX_CANDIDATE_IMAGE_BYTES:
        notes.append("文件偏大，建议压缩或重新生成")
    if suffix not in IMAGE_CANDIDATE_EXTENSIONS and suffix not in {".glb", ".gltf", ".mp3", ".wav", ".ogg"}:
        notes.append("文件格式不在常用交付格式内")
    status = "needs_review" if notes else "ready"
    return {
        "quality_status": status,
        "quality_label": "需复核" if notes else "可用",
        "quality_notes": notes,
        "size_kb": round(size_bytes / 1024, 2),
    }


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
    candidate_dicts = []
    for item in candidates:
        output_path = assets_dir / item.output_file
        quality = _candidate_quality(output_path)
        candidate_dicts.append(
            {
                "candidate_id": item.candidate_id,
                "provider": item.provider,
                "output_file": item.output_file,
                "preview_file": item.preview_file,
                "status": item.status,
                "description": item.description,
                "metadata": item.metadata,
                "created_at": datetime.now().isoformat(timespec="seconds"),
                **quality,
            }
        )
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


def _safe_upload_name(file_name: str) -> str:
    """
    把上传文件名收敛为安全文件名，避免路径穿越和奇怪控制字符。
    """
    name = Path(file_name or "asset").name.strip()
    stem = Path(name).stem or "asset"
    suffix = Path(name).suffix.lower()
    if suffix not in ALLOWED_UPLOAD_EXTENSIONS:
        raise ValueError(f"不支持的素材格式：{suffix or '无扩展名'}")
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-") or "asset"
    return f"{safe_stem}{suffix}"


def _decode_upload_content(content_base64: str) -> bytes:
    """
    解码前端传入的 base64 或 data URL 文件内容。
    """
    raw = str(content_base64 or "").strip()
    if not raw:
        raise ValueError("上传内容为空")
    if "," in raw and raw.lower().startswith("data:"):
        raw = raw.split(",", 1)[1]
    try:
        data = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("上传内容不是有效的 base64 文件") from exc
    if not data:
        raise ValueError("上传文件为空")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("上传文件超过 20MB，请先压缩后再上传")
    return data


def _optimize_uploaded_image_if_needed(upload_path: Path) -> Path:
    """
    为大尺寸位图生成轻量副本，避免单文件 playable 被一张上传图撑爆。

    macOS 本地环境优先使用系统自带 sips；没有 sips 或处理失败时保留原图。
    """
    suffix = upload_path.suffix.lower()
    if suffix not in OPTIMIZABLE_IMAGE_EXTENSIONS:
        return upload_path
    if upload_path.stat().st_size <= OPTIMIZE_IMAGE_THRESHOLD_BYTES:
        return upload_path

    sips = shutil.which("sips")
    if not sips:
        return upload_path

    optimized_path = upload_path.with_name(f"{upload_path.stem}_playable.jpg")
    try:
        subprocess.run(
            [
                sips,
                "-Z",
                "640",
                "-s",
                "format",
                "jpeg",
                "-s",
                "formatOptions",
                "70",
                str(upload_path),
                "--out",
                str(optimized_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        return upload_path

    if not optimized_path.exists() or optimized_path.stat().st_size <= 0:
        return upload_path
    if optimized_path.stat().st_size >= upload_path.stat().st_size:
        optimized_path.unlink(missing_ok=True)
        return upload_path
    return optimized_path


def upload_asset_for_manifest(
    manifest_path: str,
    asset_id: str,
    *,
    file_name: str,
    content_base64: str,
) -> Dict[str, Any]:
    """
    上传正式素材并写回 manifest。

    文件会保存在 assets/uploads/{asset_id}/ 下，并把目标资产状态改为 uploaded_asset。
    """
    path = Path(manifest_path)
    if not path.exists():
        raise FileNotFoundError(f"找不到素材清单：{path}")

    manifest = _load_json(path)
    asset = _find_asset(manifest, asset_id)
    assets_dir = path.parent
    safe_name = _safe_upload_name(file_name)
    payload = _decode_upload_content(content_base64)
    suffix = Path(safe_name).suffix.lower()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    upload_dir = assets_dir / "uploads" / re.sub(r"[^A-Za-z0-9._-]+", "_", str(asset_id)).strip("._-")
    upload_dir.mkdir(parents=True, exist_ok=True)
    output_path = upload_dir / f"{timestamp}_{safe_name}"
    output_path.write_bytes(payload)

    playable_path = _optimize_uploaded_image_if_needed(output_path)
    output_file = str(playable_path.relative_to(assets_dir))
    original_file = str(output_path.relative_to(assets_dir))
    asset["status"] = "uploaded_asset"
    asset["source"] = "upload"
    asset["output_file"] = output_file
    asset["preview_file"] = output_file if playable_path.suffix.lower() in PREVIEWABLE_IMAGE_EXTENSIONS else None
    asset["actual_size_kb"] = round(playable_path.stat().st_size / 1024, 2)
    asset["original_uploaded_file"] = original_file
    asset["original_size_kb"] = round(len(payload) / 1024, 2)
    asset["uploaded_file_name"] = safe_name
    asset["uploaded_at"] = datetime.now().isoformat(timespec="seconds")
    asset.pop("selected_candidate_id", None)
    _refresh_summary(manifest)
    _write_json(path, manifest)
    return {
        "manifest_path": path,
        "asset_id": asset_id,
        "output_file": output_file,
        "preview_file": asset.get("preview_file"),
        "actual_size_kb": asset.get("actual_size_kb"),
    }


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
