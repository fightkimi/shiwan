"""
Doubao provider 的不联网回归测试。
"""

import unittest
from unittest.mock import patch

from src.llm_providers.doubao import DoubaoProvider


class _FakeUsage:
    prompt_tokens = 21
    completion_tokens = 13


class _FakeMessage:
    content = '{"ok": true}'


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


class DoubaoProviderTests(unittest.TestCase):
    def _provider_cfg(self):
        return {
            "base_url": "https://ark.cn-beijing.volces.com/api/v3",
            "api_key_env": "DOUBAO_API_KEY",
            "model_env": "DOUBAO_MODEL",
            "default_model": "fallback-model",
            "request_timeout_sec": 9,
            "price_per_m_input": 0.1,
            "price_per_m_output": 0.3,
        }

    def test_chat_uses_env_model_and_retries_after_timeout(self):
        provider = DoubaoProvider(self._provider_cfg())
        fake_client = _FakeClient()
        provider._client = fake_client

        with patch("src.llm_providers.doubao.os.getenv", return_value="env-model-id"):
            with patch("src.llm_providers.doubao.time.sleep", return_value=None):
                result = provider.chat(
                    [{"role": "user", "content": "hello"}],
                    max_tokens=123,
                    temperature=0.2,
                )

        self.assertEqual(result, '{"ok": true}')
        self.assertEqual(fake_client.chat.completions.calls, 2)
        self.assertEqual(fake_client.chat.completions.last_kwargs["model"], "env-model-id")
        self.assertEqual(fake_client.chat.completions.last_kwargs["timeout"], 9)
        self.assertEqual(provider.usage.calls, 1)
        self.assertEqual(provider.usage.input_tokens, 21)
        self.assertEqual(provider.usage.output_tokens, 13)

    def test_get_client_sets_timeout_and_disables_sdk_retries(self):
        provider = DoubaoProvider(self._provider_cfg())

        with patch("src.llm_providers.doubao.os.getenv", return_value="dummy-key"):
            with patch("src.llm_providers.doubao.OpenAI") as mock_openai:
                mock_openai.return_value = object()
                client = provider._get_client()

        self.assertIs(client, provider._client)
        mock_openai.assert_called_once_with(
            api_key="dummy-key",
            base_url="https://ark.cn-beijing.volces.com/api/v3",
            timeout=9,
            max_retries=0,
        )

    def test_zero_timeout_disables_client_timeout(self):
        cfg = self._provider_cfg()
        cfg["request_timeout_sec"] = 0
        provider = DoubaoProvider(cfg)
        fake_client = _FakeClient()
        provider._client = fake_client

        with patch("src.llm_providers.doubao.os.getenv", return_value="env-model-id"):
            with patch("src.llm_providers.doubao.time.sleep", return_value=None):
                provider.chat(
                    [{"role": "user", "content": "hello"}],
                    max_tokens=123,
                    temperature=0.2,
                )

        self.assertIsNone(provider.request_timeout_sec)
        self.assertIsNone(fake_client.chat.completions.last_kwargs["timeout"])


if __name__ == "__main__":
    unittest.main()
