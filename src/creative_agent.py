# 创意策划 Agent
# 输入产品画像和案例库 / creative_context，产出 3 套创意方案
# 输出两个文件：
#   - creative_proposals.md    给人阅读的方案文档
#   - creative_proposals.yaml  给下游 spec_agent 解析的结构化数据

import yaml
from pathlib import Path
from src.llm_client import call_llm

# Prompt 文件和输出分隔符
PROMPT_FILE = "prompts/creative_director.md"
SIDECAR_START_MARKER = "===YAML_SIDECAR_START==="
SIDECAR_END_MARKER = "===YAML_SIDECAR_END==="
MAX_GENERATION_ATTEMPTS = 3

# 触发"测评互动类特判"时，用这些关键词识别 brief
QUIZ_TRIGGER_KEYWORDS = (
    "测评", "命理", "玄学", "mbti", "星座", "塔罗", "人格", "占卜", "恋爱测试",
    "性格测试", "前世今生", "每日抽签", "八字命盘", "运势解读",
)

# 识别"多题选择 → 出结果"形态的正向信号
QUIZ_QUESTION_SIGNALS = (
    "第一题", "第二题", "第三题", "第1题", "第2题", "第3题",
    "3道题", "3 道题", "三道题", "5道题", "5 道题", "五道题", "6道题", "6 道题", "六道题",
    "题目", "选择题", "问题", "选项", "多题", "测试", "测评",
)
QUIZ_RESULT_SIGNALS = (
    "人格", "命格", "类型结果", "测试结果", "结果页", "揭示", "揭晓", "选完",
    "完整命格解读", "完整人格解读",
)
QUIZ_ANTI_PATTERNS = (
    "擦除", "擦雾", "翻牌抽签", "翻牌", "抽签", "拖动八卦盘", "八卦盘", "单次点击",
)

# 题材分布的粗粒度校验：最多允许 1 套方案仍停留在军事/末日/战争语境里
MILITARY_KEYWORDS = (
    "部队", "基地", "僵尸", "末日", "防线", "军火", "战场", "convoy", "指挥所",
    "敌方", "敌军", "撤离", "营地", "导弹", "炮台", "战壕", "武器", "军事",
)


def _load_system_prompt():
    """
    读取创意 Agent 的 system prompt。
    """
    prompt_path = Path(PROMPT_FILE)
    if not prompt_path.exists():
        raise FileNotFoundError(
            f"❌ 找不到创意 Agent 的 Prompt 文件：{PROMPT_FILE}\n"
            f"请确认文件存在并且从项目根目录运行。"
        )
    return prompt_path.read_text(encoding="utf-8")


#   创意 Agent 默认剥离的字段：
#   - core_gameplay_tags / references 会强锚定 Agent 的思路（让它只在真实玩法里转圈），
#     所以在传给 LLM 之前剥掉，让创意真正与游戏玩法解耦。
#   - 这些字段仍然保留在原始 brief 文件里，后续 spec_agent 需要时可再注入。
CREATIVE_AGENT_STRIP_FIELDS = ("core_gameplay_tags", "references", "notes")


def _strip_anchoring_fields(product_brief):
    """
    剥离会让创意 Agent"锚定真实玩法"的字段。返回新 dict，不修改原数据。
    """
    return {
        k: v for k, v in product_brief.items() if k not in CREATIVE_AGENT_STRIP_FIELDS
    }


def _build_user_message(product_brief, cases_library):
    """
    把产品画像和案例库组装成 user message。

    参数：
        product_brief (dict): 产品画像
        cases_library (list/dict): 案例库

    返回值：
        str: 格式化后的 user message
    """
    brief_for_creative = _strip_anchoring_fields(product_brief)
    brief_yaml = yaml.dump(
        brief_for_creative, allow_unicode=True, sort_keys=False, default_flow_style=False
    )
    cases_yaml = yaml.dump(
        cases_library, allow_unicode=True, sort_keys=False, default_flow_style=False
    )

    return (
        "以下是本次任务的输入数据。请基于产品画像和案例库，按 system prompt 的要求"
        "产出 3 套创意方案（Markdown + YAML sidecar）。\n\n"
        "# 产品画像（product_brief）\n\n"
        f"```yaml\n{brief_yaml}```\n\n"
        "# 爆款案例库（cases_library）\n\n"
        f"```yaml\n{cases_yaml}```\n\n"
        "请严格按照 system prompt 里定义的输出格式返回结果。"
    )


def _build_user_message_from_context(product_brief, creative_context):
    """
    把 product_brief + creative_context 组装成更清晰的分层输入。
    人工方向 > 联网搜索结果 > 本地案例库。
    """
    brief_for_creative = _strip_anchoring_fields(product_brief)
    brief_yaml = yaml.dump(
        brief_for_creative, allow_unicode=True, sort_keys=False, default_flow_style=False
    )
    context_yaml = yaml.dump(
        creative_context, allow_unicode=True, sort_keys=False, default_flow_style=False
    )

    return (
        "以下是本次任务的输入数据。请基于产品画像和 creative_context，按 system prompt 的要求"
        "产出 3 套创意方案（Markdown + YAML sidecar）。\n\n"
        "⚠️ creative_context 内部有优先级：human_direction > assets_library > web_findings > local_cases。\n"
        "其中：\n"
        "- human_direction 是硬约束，优先满足\n"
        "- assets_library 是可复用资产清单，若合适应优先围绕现有资产设计玩法\n"
        "- web_findings 是近期灵感参考，本阶段可能为空\n"
        "- local_cases 是稳定底座，用于补足创意参考\n\n"
        "# 产品画像（product_brief）\n\n"
        f"```yaml\n{brief_yaml}```\n\n"
        "# 创意上下文（creative_context）\n\n"
        f"```yaml\n{context_yaml}```\n\n"
        "请严格按照 system prompt 里定义的输出格式返回结果。"
    )


def _normalize_text(value):
    """
    把任意值转成便于关键词匹配的字符串。
    """
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return " ".join(_normalize_text(v) for v in value)
    if isinstance(value, dict):
        return " ".join(_normalize_text(v) for v in value.values())
    return str(value).strip().lower()


def _proposal_text(proposal):
    """
    收敛 proposal 的主要文本字段，便于做规则校验。
    """
    if not isinstance(proposal, dict):
        return ""
    timeline = proposal.get("timeline", [])
    timeline_text = []
    for item in timeline:
        if isinstance(item, dict):
            timeline_text.extend(
                [
                    item.get("stage"),
                    item.get("scene"),
                    item.get("player_action"),
                    item.get("emotion"),
                ]
            )
    return _normalize_text(
        [
            proposal.get("title"),
            proposal.get("core_insight"),
            proposal.get("playstyle_one_liner"),
            proposal.get("cross_category_inspiration"),
            proposal.get("visual_style"),
            timeline_text,
        ]
    )


def _extract_case_ids(cases_library):
    """
    从案例库里提取合法 case_id 集合。
    """
    if isinstance(cases_library, dict):
        cases = cases_library.get("cases", [])
    else:
        cases = cases_library or []
    case_ids = set()
    for item in cases:
        if isinstance(item, dict) and item.get("id"):
            case_ids.add(item["id"])
    return case_ids


def _is_quiz_brief(product_brief):
    """
    判断 brief 是否属于"测评互动类特判"范围。
    """
    text = _normalize_text(
        [
            product_brief.get("category"),
            product_brief.get("sub_category"),
            product_brief.get("core_gameplay_tags"),
            product_brief.get("references"),
            product_brief.get("additional_notes"),
        ]
    )
    return any(k in text for k in QUIZ_TRIGGER_KEYWORDS)


def _looks_like_quiz_interactive(proposal):
    """
    粗略判断某套方案是否是"多题选择 → 出结果"的测评互动形态。
    """
    text = _proposal_text(proposal)
    has_question = any(sig in text for sig in QUIZ_QUESTION_SIGNALS)
    has_result = any(sig in text for sig in QUIZ_RESULT_SIGNALS)
    has_anti = any(sig in text for sig in QUIZ_ANTI_PATTERNS)
    return has_question and has_result and not has_anti


def _validate_proposals_data(product_brief, proposals_data, cases_library):
    """
    对创意 Agent 的结构化产出做最小可执行校验。

    校验目标：
    1. 挡住明显的结构问题（proposal 数量、字段缺失、case 引用非法）
    2. 挡住已知的高风险形态问题（测评类 brief 却没有测评互动方案）
    3. 在不做复杂 NLP 的前提下，粗略约束题材分布不要重新滑回战争/末日
    """
    errors = []
    if not isinstance(proposals_data, dict):
        return ["YAML sidecar 顶层必须是 dict，并包含 proposals 列表。"]

    proposals = proposals_data.get("proposals")
    if not isinstance(proposals, list):
        return ["YAML sidecar 缺少 proposals 列表。"]
    if len(proposals) != 3:
        errors.append(f"proposals 必须恰好有 3 套方案，当前是 {len(proposals)} 套。")
        return errors

    case_ids = _extract_case_ids(cases_library)
    required_ids = ["P001", "P002", "P003"]
    actual_ids = [p.get("proposal_id") for p in proposals if isinstance(p, dict)]
    if actual_ids != required_ids:
        errors.append(
            f"proposal_id 必须按顺序为 {required_ids}，当前是 {actual_ids}。"
        )

    playstyles = []
    cross_category_count = 0
    military_count = 0

    for idx, proposal in enumerate(proposals, start=1):
        if not isinstance(proposal, dict):
            errors.append(f"P{idx:03d} 不是合法对象。")
            continue

        missing_fields = [
            key for key in (
                "proposal_id",
                "title",
                "core_insight",
                "playstyle_one_liner",
                "timeline",
                "hook",
                "emotion_curve",
                "cta",
                "fail_design",
                "visual_style",
                "asset_complexity",
                "estimated_size_mb",
                "size_tier",
                "referenced_cases",
            )
            if key not in proposal
        ]
        if missing_fields:
            errors.append(
                f"{proposal.get('proposal_id', f'第{idx}套方案')} 缺少关键字段：{missing_fields}。"
            )

        playstyle = _normalize_text(proposal.get("playstyle_one_liner"))
        if playstyle:
            playstyles.append(playstyle)

        cross_category = _normalize_text(proposal.get("cross_category_inspiration"))
        if cross_category and cross_category not in {"null", "none", "无"}:
            cross_category_count += 1

        proposal_text = _proposal_text(proposal)
        if any(k in proposal_text for k in MILITARY_KEYWORDS):
            military_count += 1

        size_tier = proposal.get("size_tier")
        if size_tier not in {"standard", "premium"}:
            errors.append(
                f"{proposal.get('proposal_id', f'第{idx}套方案')} 的 size_tier 必须是 standard 或 premium。"
            )

        estimated_size = proposal.get("estimated_size_mb")
        if not isinstance(estimated_size, (int, float)) or estimated_size <= 0:
            errors.append(
                f"{proposal.get('proposal_id', f'第{idx}套方案')} 的 estimated_size_mb 必须是正数。"
            )

        referenced_cases = proposal.get("referenced_cases")
        if not isinstance(referenced_cases, list) or not (1 <= len(referenced_cases) <= 2):
            errors.append(
                f"{proposal.get('proposal_id', f'第{idx}套方案')} 必须引用 1-2 个参考案例。"
            )
        elif case_ids:
            invalid_case_ids = [cid for cid in referenced_cases if cid not in case_ids]
            if invalid_case_ids:
                errors.append(
                    f"{proposal.get('proposal_id', f'第{idx}套方案')} 引用了未在案例库声明的 case_id：{invalid_case_ids}。"
                )

    if len(set(playstyles)) != len(playstyles):
        errors.append("3 套方案的玩法套路必须明显不同，当前存在重复或近似重复的 playstyle_one_liner。")

    if cross_category_count < 1:
        errors.append("至少 1 套方案需要明确填写跨品类灵感来源。")

    if military_count > 1:
        errors.append(
            f"当前有 {military_count} 套方案仍明显停留在军事/末日/战争语境里；按 prompt，最多只能有 1 套。"
        )

    if _is_quiz_brief(product_brief):
        quiz_count = sum(1 for p in proposals if _looks_like_quiz_interactive(p))
        if quiz_count < 1:
            errors.append(
                "当前 brief 属于测评互动类，但 3 套方案里没有任何一套满足“多题选择 → 出人格/命格结果”的测评形态。"
            )

    return errors


def _build_retry_user_message(base_user_message, validation_errors, attempt):
    """
    把自动校验发现的问题回灌给模型，要求整轮重生而不是局部修补。
    """
    bullet_lines = "\n".join(f"- {err}" for err in validation_errors)
    return (
        f"{base_user_message}\n\n"
        f"## 自动校验反馈（第 {attempt - 1} 次输出未通过）\n"
        "你上一次的输出没有通过程序自动校验。请不要局部修补，也不要延续上一次的结构，"
        "请基于原始输入 **整轮重写 3 套方案**，并严格修正以下问题：\n"
        f"{bullet_lines}\n\n"
        "再次提醒：输出仍然必须是“Markdown + YAML sidecar”双段结构，且 YAML 必须可解析。"
    )


def _split_markdown_and_yaml(raw_output):
    """
    把 LLM 的原始输出切分为 Markdown 部分和 YAML sidecar 部分。

    参数：
        raw_output (str): LLM 的完整返回内容

    返回值：
        (str, str): (markdown_content, yaml_content)

    异常：
        如果找不到分隔符，抛出明确的中文错误提示。
    """
    if SIDECAR_START_MARKER not in raw_output:
        raise ValueError(
            f"❌ LLM 的返回里没有找到 YAML 分隔符 '{SIDECAR_START_MARKER}'。\n"
            f"可能是 prompt 没被正确遵守，或者输出被截断。\n"
            f"原始输出前 500 字：\n{raw_output[:500]}"
        )

    markdown_part, rest = raw_output.split(SIDECAR_START_MARKER, 1)

    if SIDECAR_END_MARKER in rest:
        yaml_part = rest.split(SIDECAR_END_MARKER, 1)[0]
    else:
        # 没有结束标记，就用剩余内容（容错处理）
        yaml_part = rest

    # 去掉可能的代码块标记（```yaml ... ```）
    yaml_part = yaml_part.strip()
    if yaml_part.startswith("```yaml"):
        yaml_part = yaml_part[len("```yaml"):].strip()
    elif yaml_part.startswith("```"):
        yaml_part = yaml_part[3:].strip()
    if yaml_part.endswith("```"):
        yaml_part = yaml_part[:-3].strip()

    return markdown_part.strip(), yaml_part.strip()


def generate_proposals(product_brief, cases_library, output_dir, creative_context=None):
    """
    产出 3 套创意方案。

    参数：
        product_brief (dict): 产品画像数据
        cases_library (list/dict): 案例库数据
        output_dir (str or Path): 输出目录
        creative_context (dict | None): 创意上下文中间产物。传入时优先使用。

    返回值：
        dict: {
            "markdown_path": Markdown 文件路径,
            "yaml_path": YAML sidecar 文件路径,
            "markdown_content": Markdown 字符串,
            "proposals_data": YAML 解析后的 dict,
        }
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. 加载 system prompt
    system_prompt = _load_system_prompt()

    # 2. 组装 user message
    if creative_context is not None:
        base_user_message = _build_user_message_from_context(product_brief, creative_context)
    else:
        base_user_message = _build_user_message(product_brief, cases_library)

    # 3. 调用 LLM（创意类任务用稍高温度）
    last_errors = []
    last_raw_output = ""
    last_yaml_content = ""
    markdown_content = ""
    proposals_data = None

    for attempt in range(1, MAX_GENERATION_ATTEMPTS + 1):
        current_user_message = (
            base_user_message
            if attempt == 1
            else _build_retry_user_message(base_user_message, last_errors, attempt)
        )

        print(f"🎨 创意策划 Agent 正在工作...（第 {attempt}/{MAX_GENERATION_ATTEMPTS} 次）")
        raw_output = call_llm(
            system_prompt=system_prompt,
            user_message=current_user_message,
            max_tokens=12000,
            temperature=0.8,
        )
        last_raw_output = raw_output

        try:
            markdown_content, yaml_content = _split_markdown_and_yaml(raw_output)
            last_yaml_content = yaml_content
            proposals_data = yaml.safe_load(yaml_content)
        except Exception as e:
            last_errors = [f"输出格式错误：{e}"]
            if attempt < MAX_GENERATION_ATTEMPTS:
                print("⚠️ 创意方案输出格式未通过自动校验，准备重试：")
                for err in last_errors:
                    print(f"   - {err}")
                continue
            break

        validation_errors = _validate_proposals_data(
            product_brief=product_brief,
            proposals_data=proposals_data,
            cases_library=cases_library,
        )
        if not validation_errors:
            break

        last_errors = validation_errors
        if attempt < MAX_GENERATION_ATTEMPTS:
            print("⚠️ 创意方案未通过自动校验，准备重试：")
            for err in validation_errors:
                print(f"   - {err}")
            proposals_data = None
            continue

    if proposals_data is None:
        debug_txt_path = output_dir / "creative_proposals_LAST_INVALID.txt"
        debug_txt_path.write_text(last_raw_output, encoding="utf-8")
        if last_yaml_content:
            debug_yaml_path = output_dir / "creative_proposals_LAST_INVALID.yaml"
            debug_yaml_path.write_text(last_yaml_content, encoding="utf-8")
        raise ValueError(
            "❌ 创意方案在多次自动重试后仍未通过校验。\n"
            f"最后一次原始输出已保存到 {debug_txt_path} 供排查。\n"
            f"最后一次校验问题：{last_errors}"
        )

    # 6. 写文件
    md_path = output_dir / "creative_proposals.md"
    yaml_path = output_dir / "creative_proposals.yaml"

    md_path.write_text(markdown_content, encoding="utf-8")
    yaml_path.write_text(last_yaml_content, encoding="utf-8")

    print(f"✅ 创意方案已生成：")
    print(f"   📄 Markdown：{md_path}")
    print(f"   📄 YAML sidecar：{yaml_path}")

    return {
        "markdown_path": md_path,
        "yaml_path": yaml_path,
        "markdown_content": markdown_content,
        "proposals_data": proposals_data,
    }


# ===== 单独运行测试 =====
if __name__ == "__main__":
    print("=" * 60)
    print("🧪 创意策划 Agent 测试")
    print("=" * 60)

    # 读取示例产品画像和案例库
    with open("inputs/example_slg.yaml", encoding="utf-8") as f:
        product_brief = yaml.safe_load(f)
    with open("config/cases_library.yaml", encoding="utf-8") as f:
        cases_library = yaml.safe_load(f)

    # 输出到 outputs/test_run/
    result = generate_proposals(
        product_brief=product_brief,
        cases_library=cases_library,
        output_dir="outputs/test_run",
    )

    # 展示生成的方案 ID 和标题
    proposals = result["proposals_data"].get("proposals", [])
    print(f"\n📊 生成了 {len(proposals)} 套方案：")
    for p in proposals:
        print(f"   - {p.get('proposal_id')}: {p.get('title')}")
        print(f"     玩法：{p.get('playstyle_one_liner')}")
        print(f"     包体：{p.get('estimated_size_mb')} MB ({p.get('size_tier')})")
        print()

    print("=" * 60)
    print("💡 查看完整方案：打开 outputs/test_run/creative_proposals.md")
    print("=" * 60)
