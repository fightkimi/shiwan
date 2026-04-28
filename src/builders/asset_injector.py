# 代码生成阶段的素材注入器（Stage B11）
#
# 目标：
#   - 读取 assets/manifest.json
#   - 把已就绪素材转成 data URI
#   - 提供给 Jinja 模板使用，保持 playable.html 单文件输出

import base64
import json
import mimetypes
from pathlib import Path
from typing import Any, Dict, Optional


READY_STATUSES = {
    "resolved_reuse",
    "resolved_preset",
    "generated_placeholder_2d",
    "generated_placeholder_3d",
    "uploaded_asset",
    "selected_candidate",
}


def empty_assets_context(*, manifest_path: Optional[str] = None, reason: str = "not_provided") -> Dict[str, Any]:
    """
    返回一个空素材上下文，保证模板里永远可以安全访问 assets。
    """
    return {
        "enabled": False,
        "manifest_path": manifest_path,
        "by_id": {},
        "by_role": {},
        "summary": {
            "ready_assets": 0,
            "embedded_assets": 0,
            "skipped_assets": 0,
            "total_inline_kb": 0.0,
            "reason": reason,
        },
    }


def _guess_mime(path: Path) -> str:
    """
    根据扩展名猜 MIME；SVG 在部分系统上可能猜不到，这里单独兜底。
    """
    suffix = path.suffix.lower()
    if suffix == ".svg":
        return "image/svg+xml"
    if suffix == ".webp":
        return "image/webp"
    if suffix == ".woff2":
        return "font/woff2"
    mime, _ = mimetypes.guess_type(str(path))
    return mime or "application/octet-stream"


def _to_data_uri(path: Path, mime_type: str) -> str:
    """
    把文件内容转成 base64 data URI。
    """
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def load_assets_for_template(manifest_path: Optional[str]) -> Dict[str, Any]:
    """
    读取 assets manifest，并生成模板可用的素材上下文。

    只内嵌已经就绪且文件存在的素材：
    - resolved_reuse
    - resolved_preset
    - generated_placeholder_2d
    - generated_placeholder_3d
    """
    if not manifest_path:
        return empty_assets_context()

    path = Path(manifest_path)
    if not path.exists():
        return empty_assets_context(manifest_path=str(path), reason="manifest_missing")

    manifest = json.loads(path.read_text(encoding="utf-8"))
    assets_dir = path.parent
    by_id: Dict[str, Dict[str, Any]] = {}
    by_role: Dict[str, list] = {}
    skipped = 0
    ready = 0
    total_inline_kb = 0.0

    for item in manifest.get("assets", []):
        if not isinstance(item, dict):
            skipped += 1
            continue

        status = item.get("status")
        output_file = item.get("output_file")
        asset_id = item.get("asset_id")
        if status not in READY_STATUSES or not output_file or not asset_id:
            skipped += 1
            continue

        file_path = (assets_dir / output_file).resolve()
        if not file_path.exists() or not file_path.is_file():
            skipped += 1
            continue

        ready += 1
        size_kb = round(file_path.stat().st_size / 1024, 2)
        total_inline_kb += size_kb
        mime_type = _guess_mime(file_path)
        entry = {
            "asset_id": str(asset_id),
            "asset_role": item.get("asset_role"),
            "asset_type": item.get("asset_type"),
            "source": item.get("source"),
            "status": status,
            "output_file": output_file,
            "mime_type": mime_type,
            "size_kb": size_kb,
            "data_uri": _to_data_uri(file_path, mime_type),
        }
        by_id[str(asset_id)] = entry
        role = item.get("asset_role")
        if role:
            by_role.setdefault(str(role), []).append(entry)

    return {
        "enabled": bool(by_id),
        "manifest_path": str(path.resolve()),
        "by_id": by_id,
        "by_role": by_role,
        "summary": {
            "ready_assets": ready,
            "embedded_assets": len(by_id),
            "skipped_assets": skipped,
            "total_inline_kb": round(total_inline_kb, 2),
            "reason": "ok" if by_id else "no_ready_assets",
        },
    }


if __name__ == "__main__":
    print("asset_injector 是内部模块，请通过 src.build 调用。")
