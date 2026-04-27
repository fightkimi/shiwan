# LLM Provider 抽象基类
#
# 所有具体 provider（MiniMax/Kimi/Doubao/Claude）都继承 BaseLLMProvider。
# 接口分层：
#   - chat(messages, ...)           → L1/L2：单轮对话，返回字符串
#   - chat_with_tools(messages, tools, ...) → L2/L3：带工具调用，返回 dict
#   - supports(capability)          → 能力查询
#
# usage 字段用于累加 token 消耗，供预算统计使用。

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set


@dataclass
class UsageStats:
    """单个 provider 实例的累计 token 消耗。"""
    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0
    # 按 config 里 price_per_m_* 算出来的美金成本
    cost_usd: float = 0.0

    def add(self, input_tokens: int, output_tokens: int, cost_usd: float) -> None:
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.calls += 1
        self.cost_usd += cost_usd


class BaseLLMProvider(ABC):
    """
    所有 LLM provider 的基类。

    子类必须实现：
        - name：provider 标识符（如 "minimax"）
        - chat(messages, ...)：单轮对话
        - chat_with_tools(messages, tools, ...)：工具调用（可选，不支持就抛 NotImplementedError）

    子类从 provider_cfg（config/llm_providers.yaml 里该 provider 的字典）初始化。
    """

    # 子类覆盖
    name: str = "base"

    def __init__(self, provider_cfg: Dict[str, Any]):
        self.cfg = provider_cfg
        self.default_model: str = provider_cfg.get("default_model", "")
        self.capabilities: Set[str] = set(provider_cfg.get("capabilities", []))
        self.price_in: float = float(provider_cfg.get("price_per_m_input", 0.0))
        self.price_out: float = float(provider_cfg.get("price_per_m_output", 0.0))
        self.usage = UsageStats()

    # ===== 必须实现 =====

    @abstractmethod
    def chat(
        self,
        messages: List[Dict[str, str]],
        *,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs: Any,
    ) -> str:
        """
        单轮对话（L1/L2）。

        参数：
            messages: OpenAI 格式的 messages 列表，如
                [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}]
            model / max_tokens / temperature: 可选覆盖默认值

        返回：
            str：模型生成的 content 字符串（已做 provider 特定的清洗，如 <think> 剥离）
        """
        ...

    # ===== 可选实现 =====

    def chat_with_tools(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        *,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        带工具调用的对话（L2/L3）。默认未实现，子类按需覆盖。

        返回：
            {"content": str | None, "tool_calls": list[dict]}
        """
        raise NotImplementedError(
            f"Provider '{self.name}' 未实现 chat_with_tools；"
            f"capabilities={sorted(self.capabilities)}"
        )

    # ===== 工具方法 =====

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities

    def _estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """按 config 里的价格估算本次调用成本（USD）。"""
        return (
            input_tokens / 1_000_000 * self.price_in
            + output_tokens / 1_000_000 * self.price_out
        )

    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} name={self.name} "
            f"model={self.default_model} caps={sorted(self.capabilities)}>"
        )
