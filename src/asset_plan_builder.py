# 素材规划构建器（Stage B5）
#
# 目标：
#   1. 如果 spec_writer 已显式产出 asset_plan，就把它归一化
#   2. 如果还没有 asset_plan，就从旧的 slots 结构兜底推导
#   3. 给后续素材阶段提供稳定的机器可读输入

from typing import Any, Dict, List, Optional, Tuple


ALLOWED_SOURCES = {"reuse", "preset", "generate_2d", "generate_3d"}


def _to_str(value: Any) -> str:
    """
    把任意值转成字符串；None 返回空串。
    """
    if value is None:
        return ""
    return str(value).strip()


def _normalize_usage(value: Any) -> List[str]:
    """
    统一 usage 为字符串数组。
    """
    if value is None:
        return []
    if isinstance(value, list):
        return [_to_str(x) for x in value if _to_str(x)]
    if isinstance(value, tuple):
        return [_to_str(x) for x in value if _to_str(x)]
    text = _to_str(value)
    return [text] if text else []


def _pick_first(data: Dict[str, Any], *keys: str) -> Any:
    """
    按顺序取第一个存在的 key。
    """
    for key in keys:
        if key in data:
            return data.get(key)
    return None


def _normalize_source(value: Any, fallback: str = "generate_2d") -> str:
    """
    规范化素材来源枚举。
    """
    text = _to_str(value).lower()
    if text in ALLOWED_SOURCES:
        return text
    return fallback


def _normalize_asset_entry(
    raw: Dict[str, Any],
    *,
    index: int,
    default_role: str = "generic_asset",
    default_type: str = "2d_image",
    default_source: str = "generate_2d",
) -> Dict[str, Any]:
    """
    把模型输出的单条 asset 计划归一化成稳定结构。

    兼容：
    - asset_id / id
    - asset_type / type
    - source / asset_source
    """
    asset_id = _pick_first(raw, "asset_id", "id")
    asset_type = _pick_first(raw, "asset_type", "type")
    source = _pick_first(raw, "source", "asset_source")

    entry = {
        "asset_id": _to_str(asset_id) or f"ASSET_{index:02d}",
        "asset_role": _to_str(raw.get("asset_role")) or default_role,
        "asset_type": _to_str(asset_type) or default_type,
        "source": _normalize_source(source, fallback=default_source),
        "asset_ref": _pick_first(raw, "asset_ref", "ref"),
        "description": _to_str(raw.get("description")),
        "dimensions": _to_str(raw.get("dimensions")) or None,
        "duration_sec": raw.get("duration_sec"),
        "usage": _normalize_usage(raw.get("usage")),
        "must_have": bool(raw.get("must_have", True)),
        "estimated_size_kb": raw.get("estimated_size_kb"),
        "notes": _to_str(raw.get("notes")),
    }
    return entry


def _build_summary(assets: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    汇总资产数量、来源分布、类型分布。
    """
    source_breakdown: Dict[str, int] = {}
    type_breakdown: Dict[str, int] = {}
    estimated_total_kb = 0

    for asset in assets:
        source = _to_str(asset.get("source")) or "unknown"
        asset_type = _to_str(asset.get("asset_type")) or "unknown"
        source_breakdown[source] = source_breakdown.get(source, 0) + 1
        type_breakdown[asset_type] = type_breakdown.get(asset_type, 0) + 1

        size_kb = asset.get("estimated_size_kb")
        if isinstance(size_kb, (int, float)):
            estimated_total_kb += int(size_kb)

    return {
        "total_assets": len(assets),
        "source_breakdown": source_breakdown,
        "type_breakdown": type_breakdown,
        "estimated_total_kb": estimated_total_kb,
    }


def _append_inferred_asset(
    assets: List[Dict[str, Any]],
    *,
    asset_id: str,
    asset_role: str,
    asset_type: str,
    source: str,
    usage: str,
    description: str = "",
    dimensions: Optional[str] = None,
    duration_sec: Optional[float] = None,
) -> None:
    """
    向推导结果里追加一条资产。
    """
    assets.append(
        {
            "asset_id": asset_id,
            "asset_role": asset_role,
            "asset_type": asset_type,
            "source": source,
            "asset_ref": None,
            "description": _to_str(description),
            "dimensions": dimensions,
            "duration_sec": duration_sec,
            "usage": [usage],
            "must_have": True,
            "estimated_size_kb": None,
            "notes": "",
        }
    )


def _infer_asset_plan_from_slots(config_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    从旧的 slots 结构推导一份最小可用的 asset_plan。

    说明：
    - 图片 / UI 默认走 generate_2d
    - 音效 / BGM 默认走 preset
    """
    template_id = _to_str(config_data.get("template_id"))
    slots = config_data.get("slots", {}) if isinstance(config_data, dict) else {}
    assets: List[Dict[str, Any]] = []

    background = slots.get("background_image")
    if isinstance(background, dict):
        _append_inferred_asset(
            assets,
            asset_id="BG_MAIN",
            asset_role="background_main",
            asset_type="2d_image",
            source="generate_2d",
            usage="slots.background_image",
            description=_to_str(background.get("description")),
            dimensions=_to_str(background.get("dimensions")) or None,
        )

    for idx, obj in enumerate(slots.get("game_objects", []) or [], start=1):
        if not isinstance(obj, dict):
            continue
        _append_inferred_asset(
            assets,
            asset_id=_to_str(obj.get("id")) or f"OBJ_{idx:02d}",
            asset_role="game_object",
            asset_type="2d_image",
            source="generate_2d",
            usage=f"slots.game_objects[{idx - 1}]",
            description=_to_str(obj.get("description")),
            dimensions=_to_str(obj.get("dimensions")) or None,
        )

    for idx, obj in enumerate(slots.get("ui_elements", []) or [], start=1):
        if not isinstance(obj, dict):
            continue
        _append_inferred_asset(
            assets,
            asset_id=_to_str(obj.get("id")) or f"UI_{idx:02d}",
            asset_role="ui_element",
            asset_type="ui_element",
            source="generate_2d",
            usage=f"slots.ui_elements[{idx - 1}]",
            description=_to_str(obj.get("description")),
            dimensions=_to_str(obj.get("dimensions")) or None,
        )

    for idx, obj in enumerate(slots.get("draggable_items", []) or [], start=1):
        if not isinstance(obj, dict):
            continue
        _append_inferred_asset(
            assets,
            asset_id=_to_str(obj.get("id")) or f"DRAG_{idx:02d}",
            asset_role="draggable_item",
            asset_type="2d_image",
            source="generate_2d",
            usage=f"slots.draggable_items[{idx - 1}]",
            description=_to_str(obj.get("label")) or _to_str(obj.get("description")),
        )

    for idx, obj in enumerate(slots.get("target_zones", []) or [], start=1):
        if not isinstance(obj, dict):
            continue
        _append_inferred_asset(
            assets,
            asset_id=_to_str(obj.get("id")) or f"ZONE_{idx:02d}",
            asset_role="target_zone",
            asset_type="ui_element",
            source="generate_2d",
            usage=f"slots.target_zones[{idx - 1}]",
            description=_to_str(obj.get("label")) or _to_str(obj.get("description")),
        )

    for idx, obj in enumerate(slots.get("sfx", []) or [], start=1):
        if not isinstance(obj, dict):
            continue
        _append_inferred_asset(
            assets,
            asset_id=_to_str(obj.get("id")) or f"SFX_{idx:02d}",
            asset_role="sfx_event",
            asset_type="sfx",
            source="preset",
            usage=f"slots.sfx[{idx - 1}]",
            description=_to_str(obj.get("description")),
            duration_sec=obj.get("duration_sec"),
        )

    bgm = slots.get("bgm")
    if isinstance(bgm, dict):
        _append_inferred_asset(
            assets,
            asset_id="BGM_MAIN",
            asset_role="bgm_loop",
            asset_type="bgm",
            source="preset",
            usage="slots.bgm",
            description=_to_str(bgm.get("description")),
            duration_sec=bgm.get("duration_sec"),
        )

    # TPL_QUIZ_HTML 这类模板通常没有 background_image/game_objects 等显式素材槽。
    # 为了不让素材阶段拿到空计划，这里按模板语义补一组最小 UI 资产。
    if template_id == "TPL_QUIZ_HTML" and not assets:
        quiz_title = _to_str(slots.get("title")) or "人格测评封面"
        result_name = ""
        results = slots.get("results", [])
        if isinstance(results, list) and results and isinstance(results[0], dict):
            result_name = _to_str(results[0].get("name"))

        _append_inferred_asset(
            assets,
            asset_id="QUIZ_BG_MAIN",
            asset_role="background_main",
            asset_type="2d_image",
            source="generate_2d",
            usage="screen.cover",
            description=f"quiz landing background for {quiz_title}",
            dimensions="750x1334",
        )
        _append_inferred_asset(
            assets,
            asset_id="QUIZ_CARD_QUESTION",
            asset_role="question_card",
            asset_type="ui_element",
            source="generate_2d",
            usage="screen.question",
            description="rounded question card, clean mobile playable ad UI",
        )
        _append_inferred_asset(
            assets,
            asset_id="QUIZ_CARD_RESULT",
            asset_role="result_card",
            asset_type="ui_element",
            source="generate_2d",
            usage="screen.result",
            description=f"result card UI for {result_name or 'personality result'}",
        )
        if isinstance(slots.get("cta"), dict):
            _append_inferred_asset(
                assets,
                asset_id="QUIZ_BTN_CTA",
                asset_role="cta_button",
                asset_type="ui_element",
                source="generate_2d",
                usage="slots.cta",
                description=_to_str(slots["cta"].get("text")) or "call to action button",
            )

    # TPL_3D_ISO_FARM 的 slots 直接描述场景语义，不一定含旧 game_objects。
    # 这里先推导 3D 模型资产契约，后续可由预设 GLB 或 AI 3D 候选填充。
    if template_id == "TPL_3D_ISO_FARM" and not assets:
        scene = slots.get("scene") if isinstance(slots.get("scene"), dict) else {}
        actors = slots.get("actors", []) if isinstance(slots.get("actors"), list) else []
        _append_inferred_asset(
            assets,
            asset_id="ISO_FARM_GROUND",
            asset_role="environment_ground",
            asset_type="3d_model",
            source="generate_3d",
            usage="scene.ground",
            description=f"isometric low-poly farm ground tile, {scene.get('ground_label') or 'green pasture'}",
        )
        _append_inferred_asset(
            assets,
            asset_id="ISO_FARM_MACHINE",
            asset_role="machine_prop",
            asset_type="3d_model",
            source="generate_3d",
            usage="scene.machine",
            description=f"cute low-poly farm machine, {scene.get('machine_label') or 'processing machine'}",
        )
        _append_inferred_asset(
            assets,
            asset_id="ISO_FARM_PLAYER",
            asset_role="player_avatar",
            asset_type="3d_model",
            source="generate_3d",
            usage="scene.player",
            description=f"low-poly farm player avatar, {scene.get('player_label') or 'farm owner'}",
        )
        _append_inferred_asset(
            assets,
            asset_id="ISO_FARM_FENCE",
            asset_role="fence_prop",
            asset_type="3d_model",
            source="generate_3d",
            usage="scene.fence",
            description="low-poly wooden fence modules for playable ad pen",
        )
        animal_type = "chicken"
        if actors and isinstance(actors[0], dict):
            animal_type = _to_str(actors[0].get("type")) or _to_str(actors[0].get("label")) or animal_type
        _append_inferred_asset(
            assets,
            asset_id="ISO_FARM_ANIMAL",
            asset_role="animal_actor",
            asset_type="3d_model",
            source="generate_3d",
            usage="slots.actors[*]",
            description=f"cute low-poly {animal_type} character, mobile playable ad style",
        )
        if isinstance(slots.get("cta"), dict):
            _append_inferred_asset(
                assets,
                asset_id="ISO_FARM_CTA",
                asset_role="cta_button",
                asset_type="ui_element",
                source="generate_2d",
                usage="slots.cta",
                description=_to_str(slots["cta"].get("text")) or "install call to action button",
            )

    return {
        "version": "1.0",
        "coverage_mode": "inferred_from_slots",
        "summary": _build_summary(assets),
        "assets": assets,
    }


def build_asset_plan(config_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    为 playable_config 构建 asset_plan。

    优先级：
      1. 若已有 asset_plan，则归一化
      2. 否则从 slots 自动推导
    """
    explicit_plan = config_data.get("asset_plan")
    if isinstance(explicit_plan, dict) and explicit_plan.get("assets"):
        normalized_assets = []
        for idx, raw in enumerate(explicit_plan.get("assets", []), start=1):
            if not isinstance(raw, dict):
                continue
            normalized_assets.append(
                _normalize_asset_entry(raw, index=idx)
            )

        return {
            "version": _to_str(explicit_plan.get("version")) or "1.0",
            "coverage_mode": "llm_declared",
            "summary": _build_summary(normalized_assets),
            "assets": normalized_assets,
        }

    return _infer_asset_plan_from_slots(config_data)


def ensure_asset_plan(config_data: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    保证 config_data 一定带有可用的 asset_plan，并补齐常见缺省字段。

    返回：
        (normalized_config, info)
    """
    normalized = dict(config_data or {})
    normalized.setdefault("params", {})
    normalized.setdefault("slots", {})
    normalized.setdefault("size_budget", {})

    asset_plan = build_asset_plan(normalized)
    normalized["asset_plan"] = asset_plan

    info = {
        "coverage_mode": asset_plan.get("coverage_mode"),
        "asset_count": len(asset_plan.get("assets", [])),
    }
    return normalized, info


if __name__ == "__main__":
    print("asset_plan_builder 是内部模块，请通过 src.spec_agent 调用。")
