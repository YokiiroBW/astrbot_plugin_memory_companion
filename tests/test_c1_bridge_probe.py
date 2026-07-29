from __future__ import annotations

import sys
import types
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if "astrabot_plugin_remember_you" not in sys.modules:
    package = types.ModuleType("astrabot_plugin_remember_you")
    package.__path__ = [str(ROOT)]
    sys.modules["astrabot_plugin_remember_you"] = package
if str(ROOT.parent) not in sys.path:
    sys.path.insert(0, str(ROOT.parent))

from astrabot_plugin_remember_you.core import bot_personal_contract
from astrabot_plugin_remember_you.core.bridge import MemoryCompanionBridge


class _PluginMustNotBeTouched:
    def __getattr__(self, name: str):
        raise AssertionError(f"probe touched plugin capability: {name}")


def test_probe_returns_ready_contract_snapshot_without_plugin_or_database_access():
    result = MemoryCompanionBridge(_PluginMustNotBeTouched()).probe_bot_personal_memory_capabilities()

    assert result["available"] is True
    assert result["read_only"] is False
    assert result["state"] == "ready"
    assert result["degraded"] is False
    assert result["warnings"] == []
    assert result["memory_domain"] == bot_personal_contract.BOT_PERSONAL_MEMORY_DOMAIN
    assert result["contract_name"] == bot_personal_contract.CONTRACT_NAME
    assert result["contract_revision"] == bot_personal_contract.CONTRACT_REVISION
    assert result["contract_fingerprint"] == bot_personal_contract.CONTRACT_FINGERPRINT
    assert result["capability_schema_version"] == bot_personal_contract.BOT_PERSONAL_CAPABILITY_SCHEMA_VERSION
    assert result["payload_schema_version"] == bot_personal_contract.BOT_PERSONAL_PAYLOAD_SCHEMA_VERSION
    assert result["windows"] == list(bot_personal_contract.WINDOW_SLUGS)
    assert result["memory_types"] == list(bot_personal_contract.BOT_PERSONAL_MEMORY_TYPES)
    assert result["max_payload_bytes"] == bot_personal_contract.BOT_PERSONAL_MAX_PAYLOAD_BYTES


def test_probe_returns_stable_negative_shape_when_contract_self_check_fails(monkeypatch):
    monkeypatch.setattr(bot_personal_contract, "contract_self_check", lambda: ["contract_fingerprint_stale: hidden"])

    result = MemoryCompanionBridge(_PluginMustNotBeTouched()).probe_bot_personal_memory_capabilities()

    assert result["available"] is False
    assert result["state"] == "negative"
    assert result["capability_state"] == "negative"
    assert result["degraded"] is True
    assert "contract_self_check_failed" in result["warnings"]
    assert "contract_fingerprint_stale" in result["warnings"]
    assert "hidden" not in result["warnings"]


def test_probe_converts_contract_check_exception_to_negative_result(monkeypatch):
    def broken_check():
        raise RuntimeError("raw prompt, user identity, session content, database object")

    monkeypatch.setattr(bot_personal_contract, "contract_self_check", broken_check)

    result = MemoryCompanionBridge(_PluginMustNotBeTouched()).probe_bot_personal_memory_capabilities()

    assert result["available"] is False
    assert result["state"] == "negative"
    assert result["capability_state"] == "negative"
    assert result["degraded"] is True
    assert result["warnings"] == ["contract_self_check_exception"]
    assert all(secret not in str(result) for secret in ("raw prompt", "user identity", "database object"))
