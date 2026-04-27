# Step 2：LLM L2 填槽
#
# 输入：模板信息（含 manifest.slots schema）、playable_config.json、创意方案 YAML
# 输出：完整的 slots dict（符合 manifest.slots 结构）
#
# 调用 provider：get_provider("code_customizer")
#   默认绑定 minimax（见 config/llm_providers.yaml）
#   可用 CLI --code-provider 临时覆盖

import json
import re
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import yaml

from src.llm_providers import get_provider

# 复用 spec_agent 同款的"代码块"抽取方式
_JSON_BLOCK_RE = re.compile(r"```json\s*\n(.*?)\n```", re.DOTALL)

_PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"


class SlotFillError(Exception):
    pass


def _prompt_path_for_template(template_id: str) -> Path:
    """
    按模板 ID 找对应的 slot_filler prompt。
    """
    mapping = {
        "TPL_QUIZ_HTML": _PROMPTS_DIR / "slot_filler_quiz.md",
        "TPL_DRAG": _PROMPTS_DIR / "slot_filler_drag.md",
        "TPL_3D_ISO_FARM": _PROMPTS_DIR / "slot_filler_3d_iso_farm.md",
    }
    if template_id not in mapping:
        raise SlotFillError(
            f"❌ 模板 {template_id} 暂未实现 LLM 填槽 prompt。"
            "当前仅支持：TPL_QUIZ_HTML / TPL_DRAG / TPL_3D_ISO_FARM"
        )
    return mapping[template_id]


def _load_prompt_template(template_id: str) -> str:
    path = _prompt_path_for_template(template_id)
    if not path.exists():
        raise SlotFillError(f"❌ 未找到 slot_filler prompt：{path}")
    return path.read_text(encoding="utf-8")


def _extract_creative_proposal(
    config: Dict[str, Any],
    creative_yaml_path: Optional[str],
) -> str:
    """
    从 playable_config.json 的 selected_proposal 或外部 creative_yaml 里提取创意方案文本。
    优先顺序：config.selected_proposal（内联）> creative_yaml_path 里按 proposal_id 找。
    """
    # Case A：config 里直接含选定方案全文（阶段 A spec_agent 可能写进去）
    sel = config.get("selected_proposal")
    if isinstance(sel, dict) and sel:
        return yaml.safe_dump(sel, allow_unicode=True, sort_keys=False)

    # Case B：从 creative_proposals.yaml 按 proposal_id 匹配
    if creative_yaml_path:
        cy_path = Path(creative_yaml_path)
        if cy_path.exists():
            data = yaml.safe_load(cy_path.read_text(encoding="utf-8"))
            target_id = config.get("proposal_id") or config.get("selected_proposal_id")
            proposals = data.get("proposals", []) if isinstance(data, dict) else []
            match = None
            if target_id:
                match = next(
                    (p for p in proposals if p.get("proposal_id") == target_id),
                    None,
                )
            if not match and proposals:
                match = proposals[0]
            if match:
                return yaml.safe_dump(match, allow_unicode=True, sort_keys=False)

    # 兜底：把 config 的语义字段直接给 LLM
    return yaml.safe_dump(
        {k: v for k, v in config.items() if k in ("template_id", "params", "size_budget")},
        allow_unicode=True,
        sort_keys=False,
    )


def _extract_manifest_slots_yaml(manifest: Dict[str, Any]) -> str:
    """把 manifest.slots 部分转回 YAML 文本，作为 prompt 输入。"""
    return yaml.safe_dump(
        {"slots": manifest.get("slots", {})},
        allow_unicode=True,
        sort_keys=False,
    )


def _parse_slots_json(raw: str) -> Dict[str, Any]:
    """
    从 LLM 原始输出中抽取 JSON。
    兼容三种情况：
      1. ```json ... ``` 代码块
      2. 直接以 { 开头的裸 JSON
      3. 前后有废话的情况下，贪婪匹配第一个 { 到最后一个 }
    """
    # 1. 代码块
    m = _JSON_BLOCK_RE.search(raw)
    if m:
        return json.loads(m.group(1))

    # 2. 裸 JSON
    stripped = raw.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        return json.loads(stripped)

    # 3. 贪婪匹配
    first = raw.find("{")
    last = raw.rfind("}")
    if first != -1 and last != -1 and last > first:
        return json.loads(raw[first : last + 1])

    raise SlotFillError(f"❌ 无法从 LLM 输出中解析出 JSON。原始输出前 300 字：\n{raw[:300]}")


def _validate_quiz_slots(slots: Dict[str, Any]) -> Tuple[str, str]:
    """
    TPL_QUIZ_HTML 的结构校验。
    """
    for key in ("title", "subtitle", "questions", "results", "cta"):
        if key not in slots:
            raise SlotFillError(f"❌ slots 缺少必需字段：{key}")

    if not isinstance(slots["questions"], list) or len(slots["questions"]) < 3:
        raise SlotFillError("❌ questions 必须是 ≥3 个元素的列表")
    if not isinstance(slots["results"], list) or len(slots["results"]) < 2:
        raise SlotFillError("❌ results 必须是 ≥2 个元素的列表")

    result_tags = {r.get("tag") for r in slots["results"] if r.get("tag")}
    option_tags = set()
    for q in slots["questions"]:
        for o in q.get("options", []):
            if o.get("tag"):
                option_tags.add(o["tag"])

    missing_in_results = option_tags - result_tags
    if missing_in_results:
        raise SlotFillError(
            f"❌ questions 里用到但 results 未声明的 tag：{missing_in_results}"
        )

    summary = (
        f"{len(slots['questions'])} 题 · "
        f"{len(slots['results'])} 个结果 · "
        f"tags={sorted({r['tag'] for r in slots['results']})}"
    )
    return "quiz", summary


def _validate_drag_slots(slots: Dict[str, Any]) -> Tuple[str, str]:
    """
    TPL_DRAG 的结构校验。
    """
    for key in (
        "title",
        "subtitle",
        "instruction_text",
        "draggable_items",
        "target_zones",
        "success_state",
        "cta",
    ):
        if key not in slots:
            raise SlotFillError(f"❌ slots 缺少必需字段：{key}")

    items = slots["draggable_items"]
    zones = slots["target_zones"]
    if not isinstance(items, list) or len(items) != 3:
        raise SlotFillError("❌ draggable_items 当前必须恰好有 3 个元素（TPL_DRAG MVP 约束）")
    if not isinstance(zones, list) or len(zones) != 3:
        raise SlotFillError("❌ target_zones 当前必须恰好有 3 个元素（TPL_DRAG MVP 约束）")
    if len(items) != len(zones):
        raise SlotFillError("❌ draggable_items 和 target_zones 的数量必须一致")

    item_keys = set()
    zone_keys = set()

    for item in items:
        for key in ("id", "label", "match_key"):
            if key not in item or not item[key]:
                raise SlotFillError(f"❌ draggable_items 有元素缺少关键字段：{key}")
        item_keys.add(item["match_key"])

    for zone in zones:
        for key in ("id", "label", "match_key"):
            if key not in zone or not zone[key]:
                raise SlotFillError(f"❌ target_zones 有元素缺少关键字段：{key}")
        zone_keys.add(zone["match_key"])

    if item_keys != zone_keys:
        raise SlotFillError(
            f"❌ draggable_items 与 target_zones 的 match_key 集合不一致："
            f"items={sorted(item_keys)} vs zones={sorted(zone_keys)}"
        )

    success_state = slots["success_state"]
    if not isinstance(success_state, dict) or not success_state.get("title"):
        raise SlotFillError("❌ success_state 必须包含 title")

    summary = (
        f"{len(items)} 个拖拽物体 · "
        f"{len(zones)} 个目标区 · "
        f"match_keys={sorted(item_keys)}"
    )
    return "drag", summary


def _validate_3d_iso_farm_slots(slots: Dict[str, Any]) -> Tuple[str, str]:
    """
    TPL_3D_ISO_FARM 的结构校验。
    """
    for key in (
        "title",
        "subtitle",
        "instruction_text",
        "score_label",
        "collect_goal",
        "scene",
        "actors",
        "success_state",
        "cta",
    ):
        if key not in slots:
            raise SlotFillError(f"❌ slots 缺少必需字段：{key}")

    actors = slots["actors"]
    if not isinstance(actors, list) or not (5 <= len(actors) <= 12):
        raise SlotFillError("❌ actors 必须是 5-12 个元素的列表（TPL_3D_ISO_FARM MVP 约束）")
    for actor in actors:
        for key in ("id", "label", "type"):
            if key not in actor or not actor[key]:
                raise SlotFillError(f"❌ actors 有元素缺少关键字段：{key}")

    goal = slots["collect_goal"]
    if not isinstance(goal, int) or goal < 1 or goal > len(actors):
        raise SlotFillError("❌ collect_goal 必须是 1 到 actors 数量之间的整数")

    scene = slots["scene"]
    if not isinstance(scene, dict) or not scene.get("theme"):
        raise SlotFillError("❌ scene 必须包含 theme")
    success_state = slots["success_state"]
    if not isinstance(success_state, dict) or not success_state.get("title"):
        raise SlotFillError("❌ success_state 必须包含 title")

    summary = f"{len(actors)} 个 3D 场景对象 · 收集目标 {goal} · theme={scene.get('theme')}"
    return "3d_iso_farm", summary


def _validate_slots(template_id: str, slots: Dict[str, Any]) -> Tuple[str, str]:
    """
    按模板 ID 路由到对应的结构校验器。
    """
    validators = {
        "TPL_QUIZ_HTML": _validate_quiz_slots,
        "TPL_DRAG": _validate_drag_slots,
        "TPL_3D_ISO_FARM": _validate_3d_iso_farm_slots,
    }
    if template_id not in validators:
        raise SlotFillError(f"❌ 模板 {template_id} 暂未实现 slots 校验器")
    return validators[template_id](slots)


def fill_slots(
    template_info: Dict[str, Any],
    config: Dict[str, Any],
    creative_yaml_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    调 LLM 填充一份完整的 slots dict。

    流程：
        1. 装填 prompt（创意方案 + manifest.slots schema）
        2. 调 get_provider("code_customizer").chat(...)
        3. 抽取 JSON + 基本校验
    """
    template_id = template_info["id"]
    prompt_tpl = _load_prompt_template(template_id)
    creative_text = _extract_creative_proposal(config, creative_yaml_path)
    manifest_slots_yaml = _extract_manifest_slots_yaml(template_info["manifest"])

    prompt = prompt_tpl.replace("{CREATIVE_PROPOSAL}", creative_text).replace(
        "{MANIFEST_SLOTS_YAML}", manifest_slots_yaml
    )

    provider = get_provider("code_customizer")
    print(f"  🧩 slot_filler 调用 {provider.name} 为 {template_id} 填槽中...")
    raw = provider.chat(
        messages=[
            {"role": "system", "content": "你只输出合法 JSON，不说其他话。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.6,   # 文案需要一点创意但不太发散
        max_tokens=4000,
    )

    slots = _parse_slots_json(raw)
    _, summary = _validate_slots(template_id, slots)
    print(f"  ✅ 解析成功：{summary}")
    return slots
