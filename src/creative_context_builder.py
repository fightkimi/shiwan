# 创意输入层构建器（Phase 1）
#
# 把三源融合设计先落地成最小可用版本：
#   - 本地案例库（已实现）
#   - 人工方向（本阶段实现）
#   - 联网搜索结果（本阶段仅预留字段，不实现）
#
# 输出统一的 creative_context dict，供 creative_agent 读取。

from typing import Any, Dict, List, Optional


def _normalize_text(value: Any) -> str:
    """
    把任意值收敛为便于做关键词匹配的字符串。
    """
    if value is None:
        return ""
    if isinstance(value, dict):
        return " ".join(_normalize_text(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return " ".join(_normalize_text(v) for v in value)
    return str(value).strip().lower()


def _parse_human_direction(direction_text: Optional[str]) -> List[str]:
    """
    把人工创意方向拆成 bullet 列表。
    支持：
      - 单行文本
      - 多行文本
      - 用户自己带的 - / * / 1. 前缀
    """
    if not direction_text:
        return []

    bullets: List[str] = []
    for raw_line in str(direction_text).splitlines():
        line = raw_line.strip()
        if not line:
            continue
        # 去掉常见的列表前缀
        for prefix in ("- ", "* ", "1. ", "2. ", "3. ", "4. ", "5. "):
            if line.startswith(prefix):
                line = line[len(prefix):].strip()
                break
        if line:
            bullets.append(line)
    return bullets


def _summarize_target_audience(audience: Any) -> str:
    """
    把 target_audience 压成一句摘要，便于 creative_context 快速阅读。
    """
    if not isinstance(audience, dict):
        return ""
    pieces = []
    if audience.get("age_range"):
        pieces.append(str(audience["age_range"]))
    if audience.get("gender"):
        pieces.append(str(audience["gender"]))
    tags = audience.get("tags")
    if isinstance(tags, list) and tags:
        pieces.append(" / ".join(str(t) for t in tags[:4]))
    if audience.get("market_region"):
        pieces.append(str(audience["market_region"]))
    return "，".join(pieces)


def _score_case(case: Dict[str, Any], product_brief: Dict[str, Any]) -> int:
    """
    用一个简单、可解释的打分把本地案例库筛到 Top-K。
    本阶段先追求稳定和可解释，不引入复杂检索。
    """
    score = 0
    brief_category = _normalize_text(product_brief.get("category"))
    brief_sub_category = _normalize_text(product_brief.get("sub_category"))
    brief_emotions = {
        x for x in _normalize_text(product_brief.get("emotion_tone")).split() if x
    }
    brief_audience = _normalize_text(product_brief.get("target_audience"))

    case_category = _normalize_text(case.get("category"))
    case_sub_category = _normalize_text(case.get("sub_category"))
    case_emotions = {
        x for x in _normalize_text(case.get("emotion_tone")).split() if x
    }
    case_audience = _normalize_text(case.get("target_audience"))

    if brief_category and brief_category == case_category:
        score += 4
    if brief_sub_category and brief_sub_category == case_sub_category:
        score += 3

    overlap_emotions = brief_emotions & case_emotions
    score += len(overlap_emotions) * 2

    if brief_audience and brief_audience and any(
        token and token in case_audience for token in brief_audience.split()
    ):
        score += 1

    trend_status = _normalize_text(case.get("trend_status"))
    if trend_status == "emerging":
        score += 2
    elif trend_status == "trending":
        score += 1
    elif trend_status == "saturated":
        score -= 1

    return score


def _select_local_cases(
    product_brief: Dict[str, Any],
    cases_library: Dict[str, Any],
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    """
    从本地案例库里筛选最值得给本轮 creative_agent 看的少量案例。
    """
    all_cases = cases_library.get("cases", []) if isinstance(cases_library, dict) else []
    ranked = []
    for idx, case in enumerate(all_cases):
        if not isinstance(case, dict):
            continue
        ranked.append((idx, _score_case(case, product_brief), case))

    ranked.sort(key=lambda item: (item[1], -item[0]), reverse=True)
    selected = [case for _, _, case in ranked[:top_k]]
    return selected


def build_creative_context(
    product_brief: Dict[str, Any],
    cases_library: Dict[str, Any],
    human_direction_text: Optional[str] = None,
    assets_context: Optional[Dict[str, Any]] = None,
    *,
    top_k_cases: int = 5,
) -> Dict[str, Any]:
    """
    构造 creative_context 中间产物。

    参数：
        product_brief: 已归一化后的产品画像
        cases_library: 本地案例库
        human_direction_text: CLI 或文件传入的人类创意方向，可空
        top_k_cases: 本地案例筛选上限，默认 5

    返回值：
        dict: creative_context
    """
    selected_cases = _select_local_cases(product_brief, cases_library, top_k=top_k_cases)
    human_bullets = _parse_human_direction(human_direction_text)

    return {
        "product_brief_summary": {
            "category": product_brief.get("category"),
            "sub_category": product_brief.get("sub_category"),
            "target_audience": _summarize_target_audience(product_brief.get("target_audience")),
            "emotion_tone": product_brief.get("emotion_tone", []),
            "conversion_goal": product_brief.get("conversion_goal"),
            "size_tier": product_brief.get("size_tier"),
            "style_preference": product_brief.get("style_preference"),
        },
        "assets_library": assets_context or {
            "enabled": False,
            "source_path": None,
            "project": None,
            "style_hint": None,
            "summary": {
                "total_assets": 0,
                "by_type": {},
                "reusable_asset_ids": [],
            },
            "items": [],
        },
        "human_direction": {
            "enabled": bool(human_bullets),
            "bullets": human_bullets,
        },
        "web_findings": {
            "enabled": False,
            "query": None,
            "items": [],
        },
        "local_cases": {
            "enabled": True,
            "selected_case_ids": [case.get("id") for case in selected_cases if case.get("id")],
            "items": selected_cases,
        },
        "fusion_policy": {
            "priority_order": [
                "human_direction",
                "assets_library",
                "web_findings",
                "local_cases",
            ],
            "notes": [
                "人工方向是硬约束，优先级最高",
                "已有 assets_library 优先考虑复用，不必一切从零生成",
                "联网搜索结果本阶段未启用，仅保留字段",
                "本地案例库是稳定底座，不要求逐条复刻",
            ],
        },
    }


if __name__ == "__main__":
    print("creative_context_builder 是内部模块，请通过 src.main 调用。")
