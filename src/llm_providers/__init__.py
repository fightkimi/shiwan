# LLM Provider 抽象层（Stage B1）
#
# 对外只暴露一个入口函数：
#   from src.llm_providers import get_provider
#   provider = get_provider("creative_agent")        # 按默认绑定
#   provider = get_provider("creative_agent", "kimi") # 强制覆盖
#
# 详见 docs/specs/2026-04-20-stage-b1-llm-provider-abstraction.md

from src.llm_providers.registry import get_provider, list_providers, list_agents

__all__ = ["get_provider", "list_providers", "list_agents"]
