"""
资产 Provider 注册表。
"""

from src.asset_providers.base import AssetProvider
from src.asset_providers.image_2d_http import Image2DHTTPAssetProvider
from src.asset_providers.local_mock import LocalMockAssetProvider


_PROVIDERS = {
    "image_2d_http": Image2DHTTPAssetProvider,
    "local_mock": LocalMockAssetProvider,
}


def list_asset_providers():
    """
    列出已接入的资产生产 provider。
    """
    return sorted(_PROVIDERS.keys())


def get_asset_provider(name: str = "local_mock") -> AssetProvider:
    """
    获取资产生产 provider 实例。
    """
    provider_name = name or "local_mock"
    cls = _PROVIDERS.get(provider_name)
    if not cls:
        raise ValueError(f"未知资产生产 provider：{provider_name}")
    return cls()
