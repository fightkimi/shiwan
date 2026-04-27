"""
资产生产 Provider 基类。
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class AssetCandidate:
    """
    单个资产候选。
    """

    candidate_id: str
    asset_id: str
    provider: str
    output_file: str
    preview_file: Optional[str]
    status: str
    description: str
    metadata: Dict[str, Any]


class AssetProvider:
    """
    资产生产 Provider 抽象。
    """

    name = "base"

    def generate_candidates(
        self,
        *,
        asset: Dict[str, Any],
        assets_dir: Path,
        count: int = 3,
    ) -> List[AssetCandidate]:
        """
        为一个 asset 生成候选。
        """
        raise NotImplementedError
