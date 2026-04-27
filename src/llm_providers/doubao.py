# Doubao / Volcengine Ark Provider adapter
#
# 火山方舟提供 OpenAI-compatible Chat Completions 接口。
# 注意：model 通常需要填写控制台里的模型 ID 或接入点 ID，因此这里支持
# DOUBAO_MODEL 环境变量覆盖 config/llm_providers.yaml 的 default_model。

import os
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


class DoubaoProvider(BaseLLMProvider):
    name = "doubao"

    def __init__(self, provider_cfg: Dict[str, Any]):
        super().__init__(provider_cfg)
        self.base_url: str = provider_cfg["base_url"]
        self.api_key_env: str = provider_cfg.get("api_key_env", "DOUBAO_API_KEY")
        self.model_env: str = provider_cfg.get("model_env", "DOUBAO_MODEL")
        raw_timeout = provider_cfg.get("request_timeout_sec", 45)
        self.request_timeout_sec: Optional[float]
        if raw_timeout in (None, "", 0, "0", "none", "None", "null"):
            self.request_timeout_sec = None
        else:
            self.request_timeout_sec = float(raw_timeout)
        self._client: Optional[OpenAI] = None

    def _get_model(self, override: Optional[str] = None) -> str:
        """
        火山方舟经常使用控制台接入点 ID 作为 model，优先从环境变量读取。
        """
        model = override or os.getenv(self.model_env) or self.default_model
        if not model:
            raise ValueError(
                f"❌ 未找到豆包模型 ID。\n"
                f"请在 .env 中设置 {self.model_env}=你的火山方舟模型ID或接入点ID"
            )
        return model

    def _get_client(self) -> OpenAI:
        if self._client is not None:
            return self._client
        api_key = os.getenv(self.api_key_env)
        if not api_key:
            raise ValueError(
                f"❌ 未找到环境变量 {self.api_key_env}！\n"
                f"请在项目根目录的 .env 文件中设置：\n"
                f"{self.api_key_env}=你的火山方舟 API Key"
            )
        self._client = OpenAI(
            api_key=api_key,
            base_url=self.base_url,
            timeout=self.request_timeout_sec,
            max_retries=0,
        )
        return self._client

    def _format_error_message(self, error: Exception) -> str:
        """
        把常见网络/鉴权/模型错误转成更容易行动的中文提示。
        """
        raw_message = str(error) or repr(error)
        lowered = raw_message.lower()
        if isinstance(error, TimeoutError) or "timeout" in lowered or "timed out" in lowered:
            if self.request_timeout_sec is None:
                return "请求超时。当前未设置客户端超时，可能是火山方舟服务端或网络链路主动中断。"
            return (
                f"请求超时（>{self.request_timeout_sec:.0f} 秒未返回）。"
                "可能是网络抖动、服务端排队，或模型响应太慢。"
            )
        if "401" in lowered or "unauthorized" in lowered or "authentication" in lowered:
            return f"鉴权失败。请检查 {self.api_key_env} 是否正确、是否开通火山方舟权限。"
        if "404" in lowered or "not found" in lowered:
            return f"模型或接入点不存在。请检查 {self.model_env} 是否填写为火山方舟控制台可调用的 ID。"
        if "connection" in lowered or "connect" in lowered:
            return "连接失败。可能是网络受限、DNS 解析异常，或火山方舟服务暂时不可达。"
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
        model = self._get_model(model)
        max_tokens = max_tokens or _DEFAULT_MAX_TOKENS
        temperature = temperature if temperature is not None else _DEFAULT_TEMPERATURE

        client = self._get_client()
        last_error: Optional[Exception] = None

        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                print(f"  🔄 [Doubao] 正在调用 LLM（第 {attempt} 次）...")
                response = client.chat.completions.create(
                    model=model,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    messages=messages,
                    timeout=self.request_timeout_sec,
                )
                result = response.choices[0].message.content or ""

                usage = getattr(response, "usage", None)
                if usage is not None:
                    in_tok = getattr(usage, "prompt_tokens", 0) or 0
                    out_tok = getattr(usage, "completion_tokens", 0) or 0
                    self.usage.add(in_tok, out_tok, self._estimate_cost(in_tok, out_tok))

                print(f"  ✅ [Doubao] LLM 调用成功（使用模型：{model}）")
                return result
            except Exception as e:
                last_error = e
                print(
                    f"  ⚠️ [Doubao] 第 {attempt} 次调用失败："
                    f"{self._format_error_message(e)}"
                )
                if attempt < _MAX_RETRIES:
                    print(f"  ⏳ {_RETRY_DELAY} 秒后重试...")
                    time.sleep(_RETRY_DELAY)

        raise RuntimeError(
            f"❌ [Doubao] LLM 调用连续 {_MAX_RETRIES} 次失败，最后一次错误：\n"
            f"{self._format_error_message(last_error) if last_error else '未知错误'}\n\n"
            "请检查：\n"
            f"1. .env 中的 {self.api_key_env} 是否正确\n"
            f"2. .env 中的 {self.model_env} 是否为火山方舟控制台可调用的模型/接入点 ID\n"
            "3. 火山方舟服务是否可用、账号是否有余额或权限"
        )
