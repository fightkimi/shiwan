# 预览页 Agent
# 输入产品画像 + 选定方案 + 设计文档 Markdown，产出一份单文件 HTML 预览页
# 输出文件：preview.html

import yaml
from pathlib import Path
from src.llm_client import call_llm

PROMPT_FILE = "prompts/preview_designer.md"


def _load_system_prompt():
    """
    读取预览页 Agent 的 system prompt。
    """
    prompt_path = Path(PROMPT_FILE)
    if not prompt_path.exists():
        raise FileNotFoundError(
            f"❌ 找不到预览页 Agent 的 Prompt 文件：{PROMPT_FILE}\n"
            f"请确认文件存在并且从项目根目录运行。"
        )
    return prompt_path.read_text(encoding="utf-8")


def _build_user_message(product_brief, selected_proposal, spec_markdown):
    """
    组装 user message：产品画像 + 选定方案 + 完整 spec 文档。
    """
    brief_yaml = yaml.dump(
        product_brief, allow_unicode=True, sort_keys=False, default_flow_style=False
    )
    proposal_yaml = yaml.dump(
        selected_proposal, allow_unicode=True, sort_keys=False, default_flow_style=False
    )

    return (
        "以下是本次任务的输入。请基于这三份资料，产出一份单文件 HTML 预览页"
        "（严格按 system prompt 的要求）。\n\n"
        "# 产品画像（product_brief）\n\n"
        f"```yaml\n{brief_yaml}```\n\n"
        "# 选定的创意方案（selected_proposal）\n\n"
        f"```yaml\n{proposal_yaml}```\n\n"
        "# 可玩切片设计文档（playable_spec_markdown，供参考提取重点）\n\n"
        f"{spec_markdown}\n\n"
        "请直接输出 HTML 文档内容，从 <!DOCTYPE html> 开始、到 </html> 结束，"
        "不要用代码块包裹，不要加任何解释文字。"
    )


def _clean_html_output(raw_output):
    """
    清理 LLM 可能误加的 markdown 代码块包裹。
    """
    text = raw_output.strip()
    if text.startswith("```html"):
        text = text[len("```html"):].strip()
    elif text.startswith("```"):
        text = text[3:].strip()
    if text.endswith("```"):
        text = text[:-3].strip()
    return text


def generate_preview(
    product_brief, selected_proposal, spec_markdown, output_dir
):
    """
    产出单文件 HTML 预览页。

    参数：
        product_brief (dict): 完整产品画像
        selected_proposal (dict): 从 creative_proposals.yaml 选出的方案
        spec_markdown (str): 上一步 spec Agent 产出的完整 Markdown 字符串
        output_dir (str or Path): 输出目录

    返回值：
        dict: {
            "html_path": 生成的 HTML 文件路径,
            "html_content": HTML 字符串,
        }
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    system_prompt = _load_system_prompt()
    user_message = _build_user_message(
        product_brief, selected_proposal, spec_markdown
    )

    print("🎨 预览页 Agent 正在工作...")
    raw_output = call_llm(
        system_prompt=system_prompt,
        user_message=user_message,
        max_tokens=16000,
        temperature=0.6,
    )

    html_content = _clean_html_output(raw_output)

    # 简单校验：必须以 <!DOCTYPE 或 <html 开头
    if not (
        html_content.lower().startswith("<!doctype")
        or html_content.lower().startswith("<html")
    ):
        raise ValueError(
            f"❌ LLM 返回的内容不是合法的 HTML 文档开头。\n"
            f"前 300 字：\n{html_content[:300]}"
        )

    html_path = output_dir / "preview.html"
    html_path.write_text(html_content, encoding="utf-8")

    print(f"✅ 预览页已生成：{html_path}")
    print(f"   打开方式：在浏览器里直接打开上面这个文件")

    return {
        "html_path": html_path,
        "html_content": html_content,
    }


# ===== 单独运行测试 =====
if __name__ == "__main__":
    print("=" * 60)
    print("🧪 预览页 Agent 测试")
    print("=" * 60)

    with open("inputs/example_slg.yaml", encoding="utf-8") as f:
        product_brief = yaml.safe_load(f)

    proposals_yaml_path = Path("outputs/test_run/creative_proposals.yaml")
    if not proposals_yaml_path.exists():
        raise FileNotFoundError(
            f"❌ 找不到创意方案文件：{proposals_yaml_path}\n"
            f"请先运行 `python -m src.creative_agent`。"
        )
    with open(proposals_yaml_path, encoding="utf-8") as f:
        proposals_data = yaml.safe_load(f)

    target_id = "P001"
    selected = None
    for p in proposals_data.get("proposals", []):
        if p.get("proposal_id") == target_id:
            selected = p
            break
    if selected is None:
        raise ValueError(f"❌ 找不到 {target_id}")

    spec_path = Path(f"outputs/test_run/playable_spec_{target_id}.md")
    if not spec_path.exists():
        raise FileNotFoundError(
            f"❌ 找不到设计文档：{spec_path}\n"
            f"请先运行 `python -m src.spec_agent`。"
        )
    spec_markdown = spec_path.read_text(encoding="utf-8")

    result = generate_preview(
        product_brief=product_brief,
        selected_proposal=selected,
        spec_markdown=spec_markdown,
        output_dir="outputs/test_run",
    )

    print(f"\n📄 HTML 字数：约 {len(result['html_content'])} 字")
    print("=" * 60)
    print(f"💡 查看预览页：open {result['html_path']}")
    print("=" * 60)
