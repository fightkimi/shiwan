"""
创意库读取与摘要模块。

创意库不同于素材库：它存的是“玩法机制 + 人群偏好 + 历史表现”，
给策划选方向、给 Agent 做创意参考。当前先使用本地 YAML，后续可以替换为数据库。
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.utils import load_yaml


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LIBRARY_PATH = ROOT / "config" / "creative_library.yaml"


def _to_list(value: Any) -> List[str]:
    """
    把 YAML 字段规范成字符串列表，避免前端和 prompt 组装时反复判断类型。
    """
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    if value:
        return [str(value)]
    return []


def _to_int(value: Any, default: int = 0) -> int:
    """
    将指标值转为 int，异常时使用默认值。
    """
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _normalize_idea(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    归一化单条创意记录。
    """
    performance = raw.get("performance") if isinstance(raw.get("performance"), dict) else {}
    return {
        "id": str(raw.get("id") or "").strip(),
        "name": str(raw.get("name") or "未命名创意").strip(),
        "creative_type": str(raw.get("creative_type") or "未分类").strip(),
        "mechanic": str(raw.get("mechanic") or "").strip(),
        "target_users": _to_list(raw.get("target_users")),
        "suited_categories": _to_list(raw.get("suited_categories")),
        "emotional_hook": str(raw.get("emotional_hook") or "").strip(),
        "best_platforms": _to_list(raw.get("best_platforms")),
        "performance": {
            "ctr_index": _to_int(performance.get("ctr_index")),
            "cvr_index": _to_int(performance.get("cvr_index")),
            "sample_size": str(performance.get("sample_size") or "").strip(),
            "status": str(performance.get("status") or "unknown").strip(),
            "note": str(performance.get("note") or "").strip(),
        },
        "creative_signals": _to_list(raw.get("creative_signals")),
        "risks": _to_list(raw.get("risks")),
    }


def load_creative_library(path: Optional[str] = None) -> Dict[str, Any]:
    """
    读取本地创意库 YAML。
    """
    library_path = Path(path) if path else DEFAULT_LIBRARY_PATH
    data = load_yaml(library_path)
    if not isinstance(data, dict):
        raise ValueError(f"❌ 创意库格式错误：{library_path}")

    ideas = []
    for raw in data.get("ideas", []):
        if isinstance(raw, dict):
            idea = _normalize_idea(raw)
            if idea["id"]:
                ideas.append(idea)

    return {
        "version": str(data.get("version") or "1.0"),
        "updated_at": str(data.get("updated_at") or ""),
        "description": str(data.get("description") or ""),
        "ideas": ideas,
    }


def summarize_creative_library(path: Optional[str] = None) -> Dict[str, Any]:
    """
    给工作台前端使用的轻量摘要。
    """
    library = load_creative_library(path)
    ideas = library["ideas"]
    top_by_ctr = sorted(
        ideas,
        key=lambda item: item.get("performance", {}).get("ctr_index", 0),
        reverse=True,
    )
    status_counts: Dict[str, int] = {}
    category_counts: Dict[str, int] = {}
    user_counts: Dict[str, int] = {}

    for idea in ideas:
        status = idea["performance"]["status"] or "unknown"
        status_counts[status] = status_counts.get(status, 0) + 1
        for category in idea["suited_categories"]:
            category_counts[category] = category_counts.get(category, 0) + 1
        for user in idea["target_users"]:
            user_counts[user] = user_counts.get(user, 0) + 1

    return {
        "version": library["version"],
        "updated_at": library["updated_at"],
        "description": library["description"],
        "summary": {
            "total_ideas": len(ideas),
            "status_counts": status_counts,
            "top_categories": sorted(category_counts.items(), key=lambda item: item[1], reverse=True)[:6],
            "top_users": sorted(user_counts.items(), key=lambda item: item[1], reverse=True)[:6],
        },
        "ideas": top_by_ctr,
    }


if __name__ == "__main__":
    print("creative_library 是内部模块，请通过 workbench 或 Agent 调用。")
