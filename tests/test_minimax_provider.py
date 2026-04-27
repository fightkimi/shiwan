"""
MiniMax provider 的不联网回归测试。

目标：
1. 单次请求超时后，会进入我们自己的重试逻辑，而不是无限挂起
2. OpenAI 客户端初始化时带上 timeout / max_retries=0，避免 SDK 和业务层双重重试
"""

import unittest
from unittest.mock import patch

from src.llm_providers.minimax import MiniMaxProvider


class _FakeUsage:
    prompt_tokens = 12
    completion_tokens = 34


class _FakeMessage:
    content = "正常返回内容"


class _FakeChoice:
    message = _FakeMessage()


class _FakeResponse:
    choices = [_FakeChoice()]
    usage = _FakeUsage()


class _FakeCompletions:
    def __init__(self):
        self.calls = 0
        self.last_kwargs = None

    def create(self, **kwargs):
        self.calls += 1
        self.last_kwargs = kwargs
        if self.calls == 1:
            raise TimeoutError("simulated timeout")
        return _FakeResponse()


class _FakeChat:
    def __init__(self):
        self.completions = _FakeCompletions()


class _FakeClient:
    def __init__(self):
        self.chat = _FakeChat()


class MiniMaxProviderTests(unittest.TestCase):
    def _provider_cfg(self):
        return {
            "base_url": "https://api.minimax.chat/v1",
            "api_key_env": "MINIMAX_API_KEY",
            "default_model": "MiniMax-M2.7-highspeed",
            "request_timeout_sec": 7,
            "strip_think_tags": True,
            "price_per_m_input": 0.2,
            "price_per_m_output": 0.8,
        }

    def test_chat_retries_after_timeout_and_passes_timeout_to_request(self):
        """
        第一次 create 超时、第二次成功时，应返回成功内容，并且每次请求都带 timeout 参数。
        """
        provider = MiniMaxProvider(self._provider_cfg())
        fake_client = _FakeClient()
        provider._client = fake_client

        with patch("src.llm_providers.minimax.time.sleep", return_value=None):
            result = provider.chat(
                [{"role": "user", "content": "hello"}],
                max_tokens=123,
                temperature=0.5,
            )

        self.assertEqual(result, "正常返回内容")
        self.assertEqual(fake_client.chat.completions.calls, 2)
        self.assertEqual(fake_client.chat.completions.last_kwargs["timeout"], 7)
        self.assertEqual(provider.usage.calls, 1)
        self.assertEqual(provider.usage.input_tokens, 12)
        self.assertEqual(provider.usage.output_tokens, 34)

    def test_get_client_sets_timeout_and_disables_sdk_retries(self):
        """
        OpenAI 客户端初始化时应显式设置 timeout 和 max_retries=0。
        """
        provider = MiniMaxProvider(self._provider_cfg())

        with patch("src.llm_providers.minimax.os.getenv", return_value="dummy-key"):
            with patch("src.llm_providers.minimax.OpenAI") as mock_openai:
                mock_openai.return_value = object()
                client = provider._get_client()

        self.assertIs(client, provider._client)
        mock_openai.assert_called_once_with(
            api_key="dummy-key",
            base_url="https://api.minimax.chat/v1",
            timeout=7,
            max_retries=0,
        )


if __name__ == "__main__":
    unittest.main()
