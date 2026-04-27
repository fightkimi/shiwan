# 设计文档 Agent
# 输入产品画像 + 选定的创意方案，产出一份可开工的可玩切片设计文档（Markdown）
# 输出文件：playable_spec_{proposal_id}.md

import json
import re
import yaml
from pathlib import Path
from src.asset_plan_builder import ensure_asset_plan
from src.llm_client import call_llm
from src.utils import dump_yaml

PROMPT_FILE = "prompts/spec_writer.md"

# 机器可读 JSON 配置的分隔符，必须和 prompts/spec_writer.md 里约定一致
CONFIG_SEPARATOR = "---CONFIG-JSON---"
# 匹配分隔符之后第一个 ```json ... ``` 代码块，抓到 JSON 原文
_CONFIG_BLOCK_RE = re.compile(
    r"---CONFIG-JSON---\s*\n+```json\s*\n(?P<json>.*?)\n```",
    re.DOTALL,
)

# 后处理：需要清理的"包体纠偏"段落标题关键词
# 模型有时会把"先估低→加料→最终合规"的纠偏过程残留在文档里，
# 这对开发是干扰（表格数字和结论对不上），我们在落盘前把这些段落删掉。
SIZE_REDO_TITLE_PATTERNS = [
    r"\*\*包体补充方案",
    r"\*\*加料方案",
    r"\*\*加料合计",
    r"加料后合计",
    r"加料后最终包体汇总",
    r"\*\*包体评估\*\*",
]

# 文档末尾的机器可读配置区，只用于下游消费，不应该出现在最终给人看的 Markdown 里。
STRUCTURED_OUTPUT_STUB_RE = re.compile(
    r"\n## 附加结构化输出[\s\S]*\Z",
)


def _load_system_prompt():
    """
    读取设计文档 Agent 的 system prompt。
    """
    prompt_path = Path(PROMPT_FILE)
    if not prompt_path.exists():
        raise FileNotFoundError(
            f"❌ 找不到设计文档 Agent 的 Prompt 文件：{PROMPT_FILE}\n"
            f"请确认文件存在并且从项目根目录运行。"
        )
    return prompt_path.read_text(encoding="utf-8")


def _find_proposal(proposals_data, proposal_id):
    """
    从 creative_proposals.yaml 解析出的数据里按 proposal_id 找出对应方案。

    参数：
        proposals_data (dict): YAML 解析结果，含 key "proposals"
        proposal_id (str): 如 "P001" / "P002" / "P003"

    返回值：
        dict: 选定的 proposal

    异常：
        找不到时抛出带可用 ID 列表的 ValueError
    """
    proposals = proposals_data.get("proposals", [])
    for p in proposals:
        if p.get("proposal_id") == proposal_id:
            return p

    available_ids = [p.get("proposal_id") for p in proposals]
    raise ValueError(
        f"❌ 在创意方案里找不到 proposal_id='{proposal_id}'。\n"
        f"可用的 ID：{available_ids}"
    )


def _postprocess_size_budget(spec_content):
    """
    清理 LLM 残留的"包体纠偏过程"文字，并把"最终合计"的数字回写到 7.8 汇总表。

    背景：
        MiniMax-M2.7 在"先估低→识别违规→加料到合规"这个流程上很固执，
        即便 prompt 明确要求只给最终单一清单，它仍然会把纠偏过程保留下来。
        导致 7.8 汇总表里是低估数字、下面又写"最终 X.X MB"，开发看到会困惑。

    本函数做两件事：
    1. 在"包体汇总"的结尾识别并删除"包体补充方案 / 加料 / 最终合计"这类段落
    2. 如果发现"最终合计：X.X MB"字样，用它替换 7.8 表里的 "**合计**" 行数字

    返回：(cleaned_content, info_dict)
        info_dict 含：stripped_blocks / rewrote_total / old_total / new_total
    """
    info = {
        "stripped_blocks": 0,
        "rewrote_total": False,
        "old_total": None,
        "new_total": None,
    }

    # Step 1: 抓"最终合计"的数字（模型常用"最终合计：约 X.X MB"或"最终合计：X,XXX KB"这种写法）
    final_total_mb = None
    m = re.search(
        r"最终合计[：:][^。\n]*?约?\s*(\d+(?:\.\d+)?)\s*MB",
        spec_content,
    )
    if m:
        final_total_mb = float(m.group(1))

    # Step 2: 清理 "包体补充方案 / 加料 / 最终合计 XX.X%" 段落
    # 策略：匹配以下模式的整段（从标题关键词 + 到下一个 "---" 或下一个 "## " 标题之前的全部内容，或 7.8 节结尾）
    patterns_to_strip = [
        # 以 ">" 起的 blockquote 块 + 后续非空行（典型的"包体补充方案"写法）
        r"\n>\s*\*\*包体(?:补充|评估)[\s\S]*?(?=\n---|\n## |\Z)",
        # 独立段落（无 blockquote）的补充方案
        r"\n\*\*包体补充方案[\s\S]*?(?=\n---|\n## |\Z)",
        r"\n\*\*加料方案[\s\S]*?(?=\n---|\n## |\Z)",
        # "加料后最终包体汇总" 整个二次汇总表（表头 + 表体到下一个 --- 或 ## ）
        r"\n###? 6?\.?8 加料后最终包体汇总[\s\S]*?(?=\n---|\n## |\Z)",
        # 独立的"加料合计"表块
        r"\n\| 加料[\s\S]*?加料合计[\s\S]*?\n(?=\n)",
    ]
    for pat in patterns_to_strip:
        new_content, n = re.subn(pat, "", spec_content)
        if n > 0:
            info["stripped_blocks"] += n
            spec_content = new_content

    # Step 3: 如果拿到了 final_total_mb，回写到 7.8 合计行
    # 7.8 合计行的典型格式：| **合计** | **4,183 KB ≈ 4.18 MB** |
    if final_total_mb is not None:
        total_row_pattern = re.compile(
            r"(\|\s*\*\*合计\*\*\s*\|\s*\*\*)([^|]+?)(\*\*\s*\|)"
        )
        m2 = total_row_pattern.search(spec_content)
        if m2:
            old = m2.group(2).strip()
            new_kb = int(final_total_mb * 1024)
            new_text = f"{new_kb:,} KB ≈ {final_total_mb} MB"
            spec_content = total_row_pattern.sub(
                lambda x: x.group(1) + new_text + x.group(3), spec_content, count=1
            )
            info["rewrote_total"] = True
            info["old_total"] = old
            info["new_total"] = new_text

    # Step 4: 去除多余空行
    spec_content = re.sub(r"\n{3,}", "\n\n", spec_content)

    return spec_content, info


def _strip_structured_output_stub(md_content):
    """
    去掉 Markdown 末尾残留的“附加结构化输出”占位段。

    豆包偶尔会先写：
        ## 附加结构化输出
        ```
    然后再输出分隔符和 JSON。
    如果后续 JSON 解析失败，这段残骸会污染最终文档。
    """
    cleaned = STRUCTURED_OUTPUT_STUB_RE.sub("", md_content).rstrip()
    return cleaned + "\n"


def _slice_balanced_json(text):
    """
    从任意文本里截出第一段花括号平衡的 JSON 对象。

    用于兜底处理：
    - 找到了分隔符，但模型没严格按 ```json 围栏输出
    - JSON 块后面又夹了说明文字或漏了 closing fence
    """
    start = text.find("{")
    if start < 0:
        return None

    depth = 0
    in_string = False
    escaped = False

    for idx in range(start, len(text)):
        ch = text[idx]

        if escaped:
            escaped = False
            continue

        if ch == "\\" and in_string:
            escaped = True
            continue

        if ch == '"':
            in_string = not in_string
            continue

        if in_string:
            continue

        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : idx + 1]

    return None


def _sanitize_json_text(json_text):
    """
    清理模型常见的“近似 JSON”问题，尽量把内容修成可解析 JSON。

    主要处理：
    - 字符串里的裸换行 / 裸制表符 / 其它控制字符
    - 文本头尾的 BOM
    """
    text = json_text.lstrip("\ufeff")
    out = []
    in_string = False
    escaped = False
    changed = text != json_text

    for ch in text:
        if escaped:
            out.append(ch)
            escaped = False
            continue

        if ch == "\\" and in_string:
            out.append(ch)
            escaped = True
            continue

        if ch == '"':
            out.append(ch)
            in_string = not in_string
            continue

        if in_string:
            if ch == "\n":
                out.append("\\n")
                changed = True
                continue
            if ch == "\r":
                out.append("\\n")
                changed = True
                continue
            if ch == "\t":
                out.append("\\t")
                changed = True
                continue
            if ord(ch) < 32:
                out.append(" ")
                changed = True
                continue
            out.append(ch)
            continue

        if ord(ch) < 32 and ch not in "\n\r\t ":
            changed = True
            continue

        out.append(ch)

    return "".join(out), changed


def _find_unescaped_quotes(text):
    """
    找出字符串中所有未被反斜杠转义的双引号位置。
    """
    positions = []
    escaped = False
    for idx, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == '"':
            positions.append(idx)
    return positions


def _escape_inner_quotes_in_value_lines(json_text):
    """
    修复单行字符串值里的裸双引号。

    典型坏例：
      "note": "启用 android:hardwareAccelerated="true" 提升性能"
    """
    changed = False
    repaired_lines = []

    for line in json_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith('"'):
            repaired_lines.append(line)
            continue

        has_trailing_comma = stripped.endswith(",")
        core = line[:-1] if has_trailing_comma else line
        quotes = _find_unescaped_quotes(core)

        if len(quotes) <= 4:
            repaired_lines.append(line)
            continue

        key_close = quotes[1]
        colon_idx = core.find(":", key_close)
        if colon_idx < 0:
            repaired_lines.append(line)
            continue

        value_open = next((q for q in quotes[2:] if q > colon_idx), None)
        value_close = quotes[-1]
        if value_open is None or value_close <= value_open:
            repaired_lines.append(line)
            continue

        mid_quote_positions = [q for q in quotes if value_open < q < value_close]
        if not mid_quote_positions:
            repaired_lines.append(line)
            continue

        parts = []
        last = 0
        for pos in mid_quote_positions:
            parts.append(core[last:pos])
            parts.append('\\"')
            last = pos + 1
        parts.append(core[last:])
        new_line = "".join(parts)
        if has_trailing_comma:
            new_line += ","
        repaired_lines.append(new_line)
        changed = True

    return "\n".join(repaired_lines), changed


def _repair_json_line_commas(json_text):
    """
    用行级启发式补逗号，并移除多余尾逗号。

    目标修复：
    - 上一行是完整值，下一行开始新的 key/item，但中间漏了逗号
    - `,}` / `,]` 这类多余尾逗号
    """
    lines = json_text.splitlines()
    changed = False

    def is_value_end(stripped):
        if not stripped:
            return False
        if stripped.endswith(","):
            return False
        return stripped.endswith(('"', "}", "]")) or re.search(
            r"(true|false|null|-?\d+(?:\.\d+)?)\s*$", stripped
        )

    def starts_new_entry(stripped):
        return bool(
            stripped.startswith('"')
            or stripped.startswith("{")
            or stripped.startswith("[")
            or re.match(r"^(true|false|null|-?\d)", stripped)
        )

    for idx, line in enumerate(lines[:-1]):
        stripped = line.strip()
        if not is_value_end(stripped):
            continue

        next_idx = idx + 1
        while next_idx < len(lines) and not lines[next_idx].strip():
            next_idx += 1
        if next_idx >= len(lines):
            continue

        next_stripped = lines[next_idx].strip()
        if next_stripped.startswith(("}", "]")):
            continue
        if not starts_new_entry(next_stripped):
            continue

        lines[idx] = line + ","
        changed = True

    repaired = "\n".join(lines)
    repaired2 = re.sub(r",(\s*[}\]])", r"\1", repaired)
    if repaired2 != repaired:
        changed = True

    return repaired2, changed


def _split_spec_and_config(raw_content):
    """
    把 LLM 返回的原始字符串切成（Markdown 部分，JSON 配置 dict）两段。

    约定：prompt 要求模型在 Markdown 末尾追加 ---CONFIG-JSON--- 分隔符，再跟
    一个 ```json ... ``` 代码块。这里抓 JSON 代码块并解析。

    返回值：
        (md_content: str, config_dict_or_none: dict | None, info: dict)

    info 字段：
        - has_separator (bool): 是否识别到分隔符
        - parse_ok (bool): JSON 是否解析成功
        - parse_error (str | None): 解析失败时的错误文本

    兜底行为：
        - 没找到分隔符：md_content = raw_content, config = None
        - 找到但 JSON 解析失败：md_content 去掉 JSON 那段残骸, config = None
        → 都不抛异常，让上游有 md 就能交付，config 缺了只是 warn
    """
    info = {
        "has_separator": False,
        "parse_ok": False,
        "parse_error": None,
        "parse_mode": None,
        "repair_applied": False,
        "raw_json_text": None,
    }

    if CONFIG_SEPARATOR not in raw_content:
        return raw_content.rstrip() + "\n", None, info

    info["has_separator"] = True

    match = _CONFIG_BLOCK_RE.search(raw_content)
    if match:
        md = _strip_structured_output_stub(raw_content[: match.start()])
        json_text = match.group("json").strip()
    else:
        # 兜底：只要找到了分隔符，就尝试从后半段按花括号平衡抓第一段 JSON 对象。
        md_part, tail = raw_content.split(CONFIG_SEPARATOR, 1)
        md = _strip_structured_output_stub(md_part)
        json_text = _slice_balanced_json(tail)
        if not json_text:
            info["parse_error"] = "找到分隔符但没抓到可用的 JSON 对象"
            return md, None, info

    info["raw_json_text"] = json_text

    parse_attempts = [
        ("strict", json_text, False),
        ("strict_false", json_text, False),
    ]
    sanitized_json, changed = _sanitize_json_text(json_text)
    if changed:
        parse_attempts.append(("sanitized", sanitized_json, True))
    quote_fixed_json, quote_fixed_changed = _escape_inner_quotes_in_value_lines(
        sanitized_json if changed else json_text
    )
    if quote_fixed_changed:
        parse_attempts.append(("quote_fixed", quote_fixed_json, True))
    comma_fixed_json, comma_fixed_changed = _repair_json_line_commas(
        quote_fixed_json if quote_fixed_changed else (sanitized_json if changed else json_text)
    )
    if comma_fixed_changed:
        parse_attempts.append(("comma_fixed", comma_fixed_json, True))

    last_error = None
    for mode, candidate, repaired in parse_attempts:
        try:
            if mode == "strict_false":
                config = json.loads(candidate, strict=False)
            else:
                config = json.loads(candidate)
            info["parse_ok"] = True
            info["parse_mode"] = mode
            info["repair_applied"] = repaired
            return md, config, info
        except json.JSONDecodeError as e:
            last_error = e

    info["parse_error"] = f"JSON 解析失败：{last_error}"
    return md, None, info


def _build_user_message(product_brief, selected_proposal, assets_context=None):
    """
    把产品画像和选定方案组装成 user message。
    """
    brief_yaml = yaml.dump(
        product_brief, allow_unicode=True, sort_keys=False, default_flow_style=False
    )
    proposal_yaml = yaml.dump(
        selected_proposal, allow_unicode=True, sort_keys=False, default_flow_style=False
    )
    assets_yaml = None
    if assets_context and assets_context.get("enabled"):
        assets_yaml = yaml.dump(
            assets_context, allow_unicode=True, sort_keys=False, default_flow_style=False
        )

    message = (
        "以下是本次任务的输入。请基于产品画像和选定的创意方案，按 system prompt "
        "的要求产出一份完整的可玩切片设计文档（Markdown）。\n\n"
        "# 产品画像（product_brief）\n\n"
        f"```yaml\n{brief_yaml}```\n\n"
        "# 选定的创意方案（selected_proposal）\n\n"
        f"```yaml\n{proposal_yaml}```\n\n"
    )
    if assets_yaml:
        message += (
            "# 已有资产库摘要（assets_context）\n\n"
            f"```yaml\n{assets_yaml}```\n\n"
            "若 assets_context 中已有合适资产，请优先在 asset_plan 中使用 "
            "`source=reuse` 并填写 `asset_ref`，避免无谓新生成。\n\n"
        )

    message += "请严格按照 system prompt 里定义的 13 章节结构输出，不要跳章，不要省略。"
    return message


def generate_spec(product_brief, proposals_data, proposal_id, output_dir, assets_context=None):
    """
    根据选定的创意方案产出详细设计文档。

    参数：
        product_brief (dict): 完整的产品画像（不剥离任何字段）
        proposals_data (dict): creative_proposals.yaml 解析后的 dict
        proposal_id (str): 用户选定的方案 ID，如 "P001"
        output_dir (str or Path): 输出目录

    返回值：
        dict: {
            "spec_path": 生成的 Markdown 文件路径,
            "spec_content": 文档字符串,
            "selected_proposal": 被使用的方案 dict,
        }
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. 找到选定方案
    selected = _find_proposal(proposals_data, proposal_id)
    print(f"📝 已选定方案：{proposal_id} · {selected.get('title')}")

    # 2. 加载 prompt
    system_prompt = _load_system_prompt()

    # 3. 组装 user message
    user_message = _build_user_message(product_brief, selected, assets_context=assets_context)

    # 4. 调用 LLM（设计文档追求精确，温度稍低），调用后做后处理清理"纠偏段落"
    print("📐 设计文档 Agent 正在工作（这份文档会比较长，请耐心等）...")
    raw_content = call_llm(
        system_prompt=system_prompt,
        user_message=user_message,
        max_tokens=20000,
        temperature=0.5,
    )

    # 5. 切分 Markdown 和机器可读的 JSON 配置（PRD 模块 ② Part B）
    spec_content, config_data, split_info = _split_spec_and_config(raw_content)
    config_debug_path = None
    if not split_info["has_separator"]:
        print("⚠️ 未识别到 ---CONFIG-JSON--- 分隔符，本次不产出 playable_config.json")
    elif not split_info["parse_ok"]:
        if split_info.get("raw_json_text"):
            config_debug_path = output_dir / "playable_config_debug.txt"
            config_debug_path.write_text(
                split_info["raw_json_text"],
                encoding="utf-8",
            )
        print(f"⚠️ JSON 配置解析失败：{split_info['parse_error']}；跳过 playable_config.json 产出")
        if config_debug_path:
            print(f"🪵 已保存原始配置片段：{config_debug_path}")
    elif config_data is not None:
        config_data, asset_info = ensure_asset_plan(config_data)
        print(
            "🧩 asset_plan 已就绪："
            f" {asset_info['asset_count']} 项资产 · "
            f"mode={asset_info['coverage_mode']}"
        )

    # 6. 后处理：去掉"包体纠偏"段落，并用"最终合计"数字回写到 7.8 汇总表
    spec_content, post_info = _postprocess_size_budget(spec_content)
    if post_info["stripped_blocks"]:
        print(
            f"🧹 后处理：清理了 {post_info['stripped_blocks']} 段'包体纠偏'文字"
        )
    if post_info["rewrote_total"]:
        print(
            f"🧹 后处理：已将 7.8 合计从 {post_info['old_total']} 回写为最终值 "
            f"{post_info['new_total']}"
        )

    # 7. 写 Markdown 文件
    spec_path = output_dir / f"playable_spec_{proposal_id}.md"
    spec_path.write_text(spec_content, encoding="utf-8")
    print(f"✅ 设计文档已生成：{spec_path}")

    # 8. 写 playable_config.json（如果解析成功）
    config_path = None
    asset_plan_path = None
    if config_data is not None:
        config_path = output_dir / "playable_config.json"
        config_path.write_text(
            json.dumps(config_data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tpl_id = config_data.get("template_id", "?")
        print(f"✅ 机器可读配置已生成：{config_path}  (template={tpl_id})")
        asset_plan_path = output_dir / "asset_plan.yaml"
        dump_yaml(config_data.get("asset_plan", {}), asset_plan_path)
        print(f"✅ 素材规划已生成：{asset_plan_path}")

    return {
        "spec_path": spec_path,
        "spec_content": spec_content,
        "config_path": config_path,
        "config_debug_path": config_debug_path,
        "asset_plan_path": asset_plan_path,
        "config_data": config_data,
        "split_info": split_info,
        "selected_proposal": selected,
    }


# ===== 单独运行测试 =====
if __name__ == "__main__":
    print("=" * 60)
    print("🧪 设计文档 Agent 测试")
    print("=" * 60)

    # 读取产品画像
    with open("inputs/example_slg.yaml", encoding="utf-8") as f:
        product_brief = yaml.safe_load(f)

    # 读取上一步创意 Agent 的产出
    proposals_yaml_path = Path("outputs/test_run/creative_proposals.yaml")
    if not proposals_yaml_path.exists():
        raise FileNotFoundError(
            f"❌ 找不到创意方案文件：{proposals_yaml_path}\n"
            f"请先运行 `python -m src.creative_agent` 产出创意方案。"
        )
    with open(proposals_yaml_path, encoding="utf-8") as f:
        proposals_data = yaml.safe_load(f)

    # 测试默认选 P001
    result = generate_spec(
        product_brief=product_brief,
        proposals_data=proposals_data,
        proposal_id="P001",
        output_dir="outputs/test_run",
    )

    print(f"\n📄 文档字数：约 {len(result['spec_content'])} 字")
    print("=" * 60)
    print(f"💡 查看完整文档：打开 {result['spec_path']}")
    print("=" * 60)
