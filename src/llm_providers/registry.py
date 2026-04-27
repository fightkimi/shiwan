# Provider 注册表：读 config/llm_providers.yaml，按 agent_name 返回对应 provider 实例
#
# 关键函数：
#   - get_provider(agent_name, override=None) -> BaseLLMProvider
#   - list_providers() -> list[str]
#   - list_agents() -> dict[str, str]
#
# 实例缓存：同一 provider 名在进程内复用同一个实例（usage 累计不丢）

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from src.llm_providers.base import BaseLLMProvider

# config/llm_providers.yaml 相对项目根目录的路径
_CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config" / "llm_providers.yaml"


@lru_cache(maxsize=1)
def _load_config() -> Dict[str, Any]:
    """读取并缓存 llm_providers.yaml。"""
    if not _CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"❌ 未找到 LLM Provider 配置文件：{_CONFIG_PATH}\n"
            f"请检查项目是否完整，或参考 docs/specs/2026-04-20-stage-b1-llm-provider-abstraction.md"
        )
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    # 基本校验
    for key in ("providers", "agent_bindings"):
        if key not in cfg:
            raise ValueError(f"❌ llm_providers.yaml 缺少必需字段：{key}")
    return cfg


def list_providers() -> List[str]:
    """列出 yaml 里声明的所有 provider 名。"""
    return list(_load_config()["providers"].keys())


def list_agents() -> Dict[str, str]:
    """返回 agent_name → provider_name 的绑定映射。"""
    return dict(_load_config()["agent_bindings"])


# 实例缓存：key 是 provider_name（不是 agent_name），同一 provider 多个 agent 共用
_INSTANCE_CACHE: Dict[str, BaseLLMProvider] = {}

# 进程级全局覆盖：命令行 --provider 会调 set_global_override()
# 优先级：get_provider 的显式 override 参数 > 全局 override > yaml agent_bindings
_GLOBAL_OVERRIDE: Optional[str] = None
# 仅覆盖代码生成类 agent（code_customizer / qa_fixer）——命令行 --code-provider
_CODE_OVERRIDE: Optional[str] = None
_CODE_AGENTS = {"code_customizer", "qa_fixer"}


def set_global_override(provider_name: Optional[str]) -> None:
    """命令行 --provider 生效入口。传 None 清除。"""
    global _GLOBAL_OVERRIDE
    _GLOBAL_OVERRIDE = provider_name


def set_code_override(provider_name: Optional[str]) -> None:
    """命令行 --code-provider 生效入口，仅作用于代码生成 agent。"""
    global _CODE_OVERRIDE
    _CODE_OVERRIDE = provider_name


def all_instances() -> Dict[str, BaseLLMProvider]:
    """返回当前进程已实例化的所有 provider（用于 usage 汇总）。"""
    return dict(_INSTANCE_CACHE)


def reset_instances() -> None:
    """清空实例缓存（用于测试）。"""
    _INSTANCE_CACHE.clear()


def get_provider(agent_name: str, override: Optional[str] = None) -> BaseLLMProvider:
    """
    按 agent 名返回对应的 LLM provider 实例。

    参数：
        agent_name：如 "creative_agent" / "spec_agent" / "code_customizer"
        override：可选，强制使用某个 provider（对应命令行 --provider 参数）

    返回：
        BaseLLMProvider 子类实例
    """
    cfg = _load_config()
    bindings: Dict[str, str] = cfg["agent_bindings"]

    # 决定用哪个 provider（优先级从高到低）
    if override:
        provider_name = override
    elif agent_name in _CODE_AGENTS and _CODE_OVERRIDE:
        provider_name = _CODE_OVERRIDE
    elif _GLOBAL_OVERRIDE:
        provider_name = _GLOBAL_OVERRIDE
    elif agent_name in bindings:
        provider_name = bindings[agent_name]
    else:
        # agent 没绑定时走 creative_agent 的默认（向后兼容调用方传新 agent_name）
        provider_name = bindings.get("creative_agent", "minimax")

    # 复用已创建的实例
    if provider_name in _INSTANCE_CACHE:
        return _INSTANCE_CACHE[provider_name]

    # 新建实例
    providers_cfg: Dict[str, Dict] = cfg["providers"]
    if provider_name not in providers_cfg:
        raise ValueError(
            f"❌ provider '{provider_name}' 未在 llm_providers.yaml 中声明。\n"
            f"可用 provider：{list(providers_cfg.keys())}"
        )
    instance = _build_adapter(provider_name, providers_cfg[provider_name])
    _INSTANCE_CACHE[provider_name] = instance
    return instance


def _build_adapter(name: str, provider_cfg: Dict[str, Any]) -> BaseLLMProvider:
    """
    按 provider 名动态 import 对应 adapter 模块并实例化。

    约定：provider 名 "xxx" 对应 src.llm_providers.xxx 模块里的 XxxProvider 类。
    Stage B1 任务 1 阶段所有 adapter 还未实现，会抛 NotImplementedError。
    """
    # 延迟 import 避免循环依赖 + 未装可选依赖时也能加载注册表
    try:
        if name == "minimax":
            from src.llm_providers.minimax import MiniMaxProvider
            return MiniMaxProvider(provider_cfg)
        if name == "kimi":
            from src.llm_providers.kimi import KimiProvider
            return KimiProvider(provider_cfg)
        if name == "doubao":
            from src.llm_providers.doubao import DoubaoProvider
            return DoubaoProvider(provider_cfg)
        if name == "claude":
            from src.llm_providers.claude import ClaudeProvider
            return ClaudeProvider(provider_cfg)
    except ModuleNotFoundError as e:
        raise NotImplementedError(
            f"❌ provider '{name}' 的 adapter 尚未实现（Stage B1 阶段仅落地 MiniMax）。\n"
            f"    原始错误：{e}\n"
            f"    可用 provider：['minimax']（其他 adapter 在 Stage B1 后续任务中补）"
        )
    raise ValueError(f"❌ 未知 provider 实现：{name}")


# ===== 单独运行：验证配置可加载、绑定正确 =====
if __name__ == "__main__":
    print("=" * 50)
    print("🧪 LLM Provider 注册表自检（不联网）")
    print("=" * 50)
    print(f"📄 配置文件：{_CONFIG_PATH}")
    print(f"📦 已声明 providers：{list_providers()}")
    print("\n🔗 Agent 绑定：")
    for agent, provider in list_agents().items():
        print(f"    {agent:<20s} → {provider}")
    print("\n✅ 配置加载正常")
