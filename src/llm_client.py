# 向后兼容 shim（Stage B1 起）
#
# 本模块的历史职责已迁移到 src.llm_providers 抽象层。
# 为了不破坏阶段 A 已跑通的 creative_agent / spec_agent / preview_agent（它们直接 import call_llm），
# 保留 call_llm(system_prompt, user_message, ...) 函数原有签名，内部改为走 get_provider()。
#
# 新代码请直接使用：
#     from src.llm_providers import get_provider
#     provider = get_provider("creative_agent")
#     content = provider.chat([{"role": "system", ...}, {"role": "user", ...}])
#
# 详见 docs/specs/2026-04-20-stage-b1-llm-provider-abstraction.md

from typing import Optional

from src.llm_providers import get_provider

# 阶段 A 代码里引用过的默认值保留导出，避免外部有人 import 这些常量时炸
DEFAULT_MODEL = "MiniMax-M2.7-highspeed"
DEFAULT_MAX_TOKENS = 8000
DEFAULT_TEMPERATURE = 0.7

# 兼容用的 agent 名。阶段 A 的三个 agent 都走 creative_agent 的绑定（都是 L1 文本生成）。
# 未来如果想让 spec_agent 切别的 provider，改 config/llm_providers.yaml 即可。
_LEGACY_AGENT_NAME = "creative_agent"


def call_llm(
    system_prompt: str,
    user_message: str,
    model: Optional[str] = None,
    max_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
) -> str:
    """
    向后兼容入口：阶段 A 的 3 个 agent 通过这个函数调用 LLM。

    内部走 llm_providers 抽象层，默认使用 creative_agent 的绑定（按 yaml 配置）。

    参数：
        system_prompt (str): 系统提示词
        user_message (str): 用户消息
        model (str | None): 模型名；None 时用 provider 默认模型
        max_tokens (int | None): 最大输出 tokens
        temperature (float | None): 温度

    返回：
        str: LLM 生成内容（已做 provider 特定的清洗，如 MiniMax 的 <think> 剥离）
    """
    provider = get_provider(_LEGACY_AGENT_NAME)
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]
    return provider.chat(
        messages,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
    )


# ===== 单独运行：连通性测试 =====
if __name__ == "__main__":
    print("=" * 50)
    print("🧪 LLM 客户端连通性测试（通过 shim 走 provider 抽象层）")
    print("=" * 50)
    try:
        result = call_llm(
            system_prompt="你是一个友好的助手。",
            user_message="请用一句话介绍你自己。",
        )
        print(f"\n📝 LLM 回复：{result}")
        print("\n✅ 测试通过！shim → provider → MiniMax 全链路工作正常。")
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
