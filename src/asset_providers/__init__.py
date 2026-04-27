"""
资产生产 Provider 抽象层。

Stage C 先落地本地 mock provider，后续 2D/3D 外部生成模型都接到这里。
"""

from src.asset_providers.base import AssetCandidate, AssetProvider
from src.asset_providers.registry import get_asset_provider, list_asset_providers

__all__ = [
    "AssetCandidate",
    "AssetProvider",
    "get_asset_provider",
    "list_asset_providers",
]
