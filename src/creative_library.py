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


def _to_asset_list(value: Any) -> List[Dict[str, str]]:
    """
    规范详情页里的美术资源列表。
    """
    if not isinstance(value, list):
        return []
    assets: List[Dict[str, str]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        assets.append(
            {
                "module": str(item.get("module") or "").strip(),
                "asset_type": str(item.get("asset_type") or "").strip(),
                "quantity": str(item.get("quantity") or "").strip(),
                "notes": str(item.get("notes") or "").strip(),
            }
        )
    return assets


def _default_detail(idea: Dict[str, Any], raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    为旧创意补一份可展示详情，避免详情弹层出现空白。
    """
    signals = _to_list(raw.get("creative_signals"))
    risks = _to_list(raw.get("risks"))
    return {
        "production_format": str(raw.get("production_format") or "2D / 3D 视玩法而定").strip(),
        "gameplay_intro": idea["mechanic"] or idea["emotional_hook"],
        "gameplay_reference": _to_list(raw.get("gameplay_reference")) or ["本地创意库样例"],
        "rule_points": signals[:4] or [idea["mechanic"]],
        "interface_details": [
            idea["emotional_hook"],
            "保留清晰的交互目标、反馈动效和最终 CTA。",
            *(risks[:1] if risks else []),
        ],
        "art_assets": _to_asset_list(raw.get("art_assets")) or [
            {"module": "UI", "asset_type": "主界面信息条 / CTA", "quantity": "1 套", "notes": "根据玩法展示进度、奖励或结果。"},
            {"module": "场景", "asset_type": "主背景 / 操作区域", "quantity": "1 套", "notes": "承载核心互动与视觉主题。"},
            {"module": "角色/道具", "asset_type": "核心交互对象", "quantity": "3-6 个", "notes": "根据玩法拆分为可点击、可拖拽或可升级对象。"},
            {"module": "动效", "asset_type": "成功 / 失败 / 奖励反馈", "quantity": "1 套", "notes": "保证用户操作后有明确反馈。"},
        ],
    }


def _normalize_idea(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    归一化单条创意记录。
    """
    performance = raw.get("performance") if isinstance(raw.get("performance"), dict) else {}
    idea = {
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
            "data_source": str(performance.get("data_source") or "sample_reference").strip(),
            "data_source_label": str(performance.get("data_source_label") or "样例参考").strip(),
            "status": str(performance.get("status") or "unknown").strip(),
            "note": str(performance.get("note") or "").strip(),
        },
        "creative_signals": _to_list(raw.get("creative_signals")),
        "risks": _to_list(raw.get("risks")),
    }
    detail = raw.get("detail") if isinstance(raw.get("detail"), dict) else {}
    normalized_detail = _default_detail(idea, raw)
    if detail:
        normalized_detail.update(
            {
                "production_format": str(detail.get("production_format") or normalized_detail["production_format"]).strip(),
                "gameplay_intro": str(detail.get("gameplay_intro") or normalized_detail["gameplay_intro"]).strip(),
                "gameplay_reference": _to_list(detail.get("gameplay_reference")) or normalized_detail["gameplay_reference"],
                "rule_points": _to_list(detail.get("rule_points")) or normalized_detail["rule_points"],
                "interface_details": _to_list(detail.get("interface_details")) or normalized_detail["interface_details"],
                "art_assets": _to_asset_list(detail.get("art_assets")) or normalized_detail["art_assets"],
            }
        )
    idea["detail"] = normalized_detail
    return idea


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
    source_counts: Dict[str, int] = {}

    for idea in ideas:
        performance = idea["performance"]
        status = performance["status"] or "unknown"
        status_counts[status] = status_counts.get(status, 0) + 1
        source = performance.get("data_source_label") or performance.get("data_source") or "未知来源"
        source_counts[source] = source_counts.get(source, 0) + 1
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
            "source_counts": source_counts,
            "top_categories": sorted(category_counts.items(), key=lambda item: item[1], reverse=True)[:6],
            "top_users": sorted(user_counts.items(), key=lambda item: item[1], reverse=True)[:6],
        },
        "ideas": top_by_ctr,
    }


if __name__ == "__main__":
    print("creative_library 是内部模块，请通过 workbench 或 Agent 调用。")
