"""
外部 2D 图像生成 Provider（Stage C2）。

这个 provider 使用 OpenAI-compatible 的 HTTP 图像生成接口：
- 请求：POST {PLAYMAKER_IMAGE_API_URL}
- 鉴权：Bearer {PLAYMAKER_IMAGE_API_KEY}
- 返回：支持 data[0].b64_json / data[0].url / data:image/*;base64

它不会直接覆盖正式素材，只会生成候选文件，仍由工作台用户选择。
"""

import base64
import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.asset_providers.base import AssetCandidate, AssetProvider


SUPPORTED_2D_TYPES = {"2d_image", "ui_image", "ui_element", "game_object"}


@dataclass
class GeneratedImage:
    """
    外部图像服务返回的单张图片。
    """

    content: bytes
    extension: str
    mime_type: str
    source: str


def _safe_slug(value: Any) -> str:
    """
    生成安全文件名片段。
    """
    text = str(value or "").strip().lower()
    return re.sub(r"[^a-z0-9._-]+", "_", text).strip("._-") or "asset"


def _is_2d_asset(asset: Dict[str, Any]) -> bool:
    """
    判断资产是否适合走 2D 图像生成。
    """
    asset_type = str(asset.get("asset_type") or "").strip()
    if asset_type in SUPPORTED_2D_TYPES:
        return True
    if asset_type.startswith("3d_") or asset_type in {"3d_model", "sfx", "bgm", "audio"}:
        return False
    role = str(asset.get("asset_role") or "")
    return role in {"background_main", "ui_element", "game_object"}


def _asset_size(asset: Dict[str, Any], configured_size: str) -> str:
    """
    按资产用途选择默认尺寸。
    """
    if configured_size and configured_size.lower() != "auto":
        return configured_size
    role = str(asset.get("asset_role") or "")
    asset_type = str(asset.get("asset_type") or "")
    if role == "background_main" or asset_type == "2d_image":
        return "1024x1792"
    return "1024x1024"


def _asset_prompt(asset: Dict[str, Any], index: int) -> str:
    """
    根据 manifest 中的资产描述生成图像提示词。
    """
    asset_id = str(asset.get("asset_id") or "ASSET")
    role = str(asset.get("asset_role") or "")
    asset_type = str(asset.get("asset_type") or "")
    description = str(asset.get("description") or "")
    style_hint = str(asset.get("style_hint") or "")
    transparent_hint = (
        "transparent background, isolated game UI asset"
        if role in {"ui_element", "game_object"} or asset_type in {"ui_image", "ui_element"}
        else "complete mobile playable ad background"
    )
    return (
        f"Create a polished 2D mobile playable ad asset. "
        f"Asset id: {asset_id}. Role: {role}. Type: {asset_type}. "
        f"Description: {description}. Style: {style_hint or 'clean casual game art, production quality'}. "
        f"Variant {index}. Requirements: {transparent_hint}, no text, no watermark, game-ready composition."
    )


def _mime_extension(mime_type: str, fallback: str = ".png") -> str:
    """
    根据 content-type 推断文件后缀。
    """
    mime = mime_type.split(";")[0].strip().lower()
    return {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/webp": ".webp",
    }.get(mime, fallback)


def _detect_image_extension(content: bytes, fallback: str = ".png") -> str:
    """
    从文件头兜底识别常见图片格式。
    """
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"
    return fallback


class Image2DHTTPAssetProvider(AssetProvider):
    """
    通过外部 HTTP 图像生成接口生成 2D 候选素材。
    """

    name = "image_2d_http"

    def _config(self) -> Dict[str, Any]:
        api_url = os.getenv("PLAYMAKER_IMAGE_API_URL", "").strip()
        api_key = os.getenv("PLAYMAKER_IMAGE_API_KEY", "").strip()
        model = os.getenv("PLAYMAKER_IMAGE_MODEL", "").strip()
        size = os.getenv("PLAYMAKER_IMAGE_SIZE", "auto").strip() or "auto"
        response_format = os.getenv("PLAYMAKER_IMAGE_RESPONSE_FORMAT", "b64_json").strip() or "b64_json"
        timeout_raw = os.getenv("PLAYMAKER_IMAGE_TIMEOUT_SECONDS", "120").strip() or "120"
        try:
            timeout = int(timeout_raw)
        except ValueError:
            timeout = 120
        if not api_url or not api_key or not model:
            raise RuntimeError(
                "2D 图像生成服务未配置。请在 .env 中设置 "
                "PLAYMAKER_IMAGE_API_URL、PLAYMAKER_IMAGE_API_KEY、PLAYMAKER_IMAGE_MODEL。"
            )
        return {
            "api_url": api_url,
            "api_key": api_key,
            "model": model,
            "size": size,
            "response_format": response_format,
            "timeout": timeout,
        }

    def _download_image_url(self, url: str, *, config: Dict[str, Any]) -> GeneratedImage:
        """
        下载图像 URL。大多数图像接口会返回临时签名 URL，这里不附加鉴权头。
        """
        if url.startswith("data:image/"):
            meta, _, data = url.partition(",")
            mime_type = meta.removeprefix("data:").split(";")[0] or "image/png"
            content = base64.b64decode(data)
            return GeneratedImage(
                content=content,
                extension=_mime_extension(mime_type, _detect_image_extension(content)),
                mime_type=mime_type,
                source="data_url",
            )

        request = urllib.request.Request(url, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=config["timeout"]) as response:
                content = response.read()
                mime_type = response.headers.get("Content-Type", "image/png")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"2D 图片下载失败：HTTP {exc.code} {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"2D 图片下载失败：{exc.reason}") from exc

        extension = _mime_extension(mime_type, _detect_image_extension(content))
        return GeneratedImage(content=content, extension=extension, mime_type=mime_type, source="url")

    def _request_image(self, *, prompt: str, config: Dict[str, Any], size: str) -> GeneratedImage:
        """
        调用外部图像生成接口，返回图片内容。
        """
        payload = {
            "model": config["model"],
            "prompt": prompt,
            "n": 1,
            "size": size,
            "response_format": config["response_format"],
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            config["api_url"],
            data=body,
            headers={
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=config["timeout"]) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"2D 图像生成失败：HTTP {exc.code} {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"2D 图像生成服务连接失败：{exc.reason}") from exc

        data = json.loads(raw)
        items = data.get("data") or []
        if not items or not isinstance(items[0], dict):
            raise RuntimeError("2D 图像生成服务返回为空。")
        b64 = items[0].get("b64_json")
        if b64:
            content = base64.b64decode(str(b64))
            return GeneratedImage(
                content=content,
                extension=_detect_image_extension(content),
                mime_type="image/png",
                source="b64_json",
            )
        url = items[0].get("url")
        if url:
            return self._download_image_url(str(url), config=config)
        raise RuntimeError("2D 图像生成服务未返回图片内容；请确认接口返回 b64_json 或 url。")

    def generate_candidates(
        self,
        *,
        asset: Dict[str, Any],
        assets_dir: Path,
        count: int = 3,
    ) -> List[AssetCandidate]:
        if not _is_2d_asset(asset):
            raise ValueError("2D 图像生成服务仅支持背景、UI、道具等图像资产。3D/音频资产请使用上传或系统生成。")

        config = self._config()
        asset_id = str(asset.get("asset_id") or "ASSET")
        size = _asset_size(asset, str(config["size"]))
        slug = _safe_slug(asset_id)
        target_dir = assets_dir / "candidates" / slug
        target_dir.mkdir(parents=True, exist_ok=True)

        candidates: List[AssetCandidate] = []
        for index in range(1, max(1, count) + 1):
            candidate_id = f"{slug}_ai2d_{index:02d}"
            prompt = _asset_prompt(asset, index)
            image = self._request_image(prompt=prompt, config=config, size=size)
            output_path = target_dir / f"{candidate_id}{image.extension}"
            output_path.write_bytes(image.content)
            metadata = {
                "candidate_id": candidate_id,
                "asset_id": asset_id,
                "provider": self.name,
                "model": config["model"],
                "size": size,
                "response_format": config["response_format"],
                "source": image.source,
                "mime_type": image.mime_type,
                "prompt": prompt,
            }
            (target_dir / f"{candidate_id}.json").write_text(
                json.dumps(metadata, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            output_rel = str(output_path.relative_to(assets_dir))
            candidates.append(
                AssetCandidate(
                    candidate_id=candidate_id,
                    asset_id=asset_id,
                    provider=self.name,
                    output_file=output_rel,
                    preview_file=output_rel,
                    status="candidate_ready",
                    description=f"2D 图像生成候选 {index}",
                    metadata=metadata,
                )
            )

        return candidates
