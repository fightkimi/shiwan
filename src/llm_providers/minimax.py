# MiniMax Provider adapter
#
# 从阶段 A 的 src/llm_client.py 迁移而来，保留：
#   - <think>...</think> 剥离
#   - 空内容兜底（剥离后为空时返回原始内容）
#   - 3 次重试 + 2 秒间隔
#
# 走 OpenAI 兼容接口（base_url 指向 MiniMax），使用 openai SDK。

import os
import re
import time
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from openai import OpenAI

from src.llm_providers.base import BaseLLMProvider

load_dotenv()

_MAX_RETRIES = 3
_RETRY_DELAY = 2
_DEFAULT_MAX_TOKENS = 8000
_DEFAULT_TEMPERATURE = 0.7
_THINK_TAG_RE = re.compile(r"<think>.*?</think>\s*", flags=re.DOTALL)


class MiniMaxProvider(BaseLLMProvider):
    name = "minimax"

    def __init__(self, provider_cfg: Dict[str, Any]):
        super().__init__(provider_cfg)
        self.base_url: str = provider_cfg["base_url"]
        self.api_key_env: str = provider_cfg.get("api_key_env", "MINIMAX_API_KEY")
        self.strip_think: bool = bool(provider_cfg.get("strip_think_tags", True))
        self.request_timeout_sec: float = float(provider_cfg.get("request_timeout_sec", 45))
        self._client: Optional[OpenAI] = None

    def _get_client(self) -> OpenAI:
        if self._client is not None:
            return self._client
        api_key = os.getenv(self.api_key_env)
        if not api_key:
            raise ValueError(
                f"❌ 未找到环境变量 {self.api_key_env}！\n"
                f"请在项目根目录的 .env 文件中设置：\n"
                f"{self.api_key_env}=你的密钥"
            )
        # 关闭 SDK 内建重试，避免和我们自己的 3 次重试叠加，导致等待时间失控。
        self._client = OpenAI(
            api_key=api_key,
            base_url=self.base_url,
            timeout=self.request_timeout_sec,
            max_retries=0,
        )
        return self._client

    def _format_error_message(self, error: Exception) -> str:
        """
        把不同类型的网络 / 超时异常转换成更清晰的中文说明。
        """
        error_name = error.__class__.__name__
        raw_message = str(error) or repr(error)
        lowered = raw_message.lower()

        if isinstance(error, TimeoutError) or "timeout" in lowered or "timed out" in lowered:
            return (
                f"请求超时（>{self.request_timeout_sec:.0f} 秒未返回）。"
                "可能是网络抖动、服务端排队，或 prompt 过长导致响应太慢。"
            )
        if "connection" in lowered or "connect" in lowered:
            return "连接失败。可能是网络受限、DNS 解析异常，或 MiniMax 服务暂时不可达。"
        return raw_message

    def chat(
        self,
        messages: List[Dict[str, str]],
        *,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs: Any,
    ) -> str:
        model = model or self.default_model
        max_tokens = max_tokens or _DEFAULT_MAX_TOKENS
        temperature = temperature if temperature is not None else _DEFAULT_TEMPERATURE

        client = self._get_client()
        last_error: Optional[Exception] = None

        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                print(f"  🔄 [MiniMax] 正在调用 LLM（第 {attempt} 次）...")
                response = client.chat.completions.create(
                    model=model,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    messages=messages,
                    timeout=self.request_timeout_sec,
                )

                raw_result = response.choices[0].message.content or ""
                cleaned = (
                    _THINK_TAG_RE.sub("", raw_result) if self.strip_think else raw_result
                )

                # 累计 usage（用于预算统计）
                usage = getattr(response, "usage", None)
                if usage is not None:
                    in_tok = getattr(usage, "prompt_tokens", 0) or 0
                    out_tok = getattr(usage, "completion_tokens", 0) or 0
                    self.usage.add(in_tok, out_tok, self._estimate_cost(in_tok, out_tok))

                # 空内容兜底：剥离后全空但原始非空时返回原始
                if not cleaned.strip() and raw_result.strip():
                    print(
                        "  ⚠️ 剥离 <think> 后内容为空，可能是 max_tokens 不够或 prompt 过长。"
                        "返回原始内容（含 think 段），请检查输出质量或增大 max_tokens。"
                    )
                    print(f"  📏 原始内容长度：{len(raw_result)} 字")
                    print(f"  ✅ [MiniMax] LLM 调用成功（使用模型：{model}）")
                    return raw_result

                print(f"  ✅ [MiniMax] LLM 调用成功（使用模型：{model}）")
                return cleaned

            except Exception as e:
                last_error = e
                print(
                    f"  ⚠️ [MiniMax] 第 {attempt} 次调用失败："
                    f"{self._format_error_message(e)}"
                )
                if attempt < _MAX_RETRIES:
                    print(f"  ⏳ {_RETRY_DELAY} 秒后重试...")
                    time.sleep(_RETRY_DELAY)

        raise RuntimeError(
            f"❌ [MiniMax] LLM 调用连续 {_MAX_RETRIES} 次失败，最后一次错误：\n"
            f"{self._format_error_message(last_error) if last_error else '未知错误'}\n\n"
            "可能的原因：\n"
            "1. API Key 不正确或已过期\n"
            "2. 网络连接问题或请求超时\n"
            "3. MiniMax 服务暂时不可用\n"
            f"请检查 .env 文件中的 {self.api_key_env} 是否正确。"
        )
