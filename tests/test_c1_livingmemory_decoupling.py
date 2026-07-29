from __future__ import annotations

import sys
import types
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if "astrbot_plugin_remember_you" not in sys.modules:
    package = types.ModuleType("astrbot_plugin_remember_you")
    package.__path__ = [str(ROOT)]
    sys.modules["astrbot_plugin_remember_you"] = package
if str(ROOT.parent) not in sys.path:
    sys.path.insert(0, str(ROOT.parent))

from astrbot_plugin_remember_you.core.bridge import MemoryCompanionBridge
from astrbot_plugin_remember_you.core.config import ConfigView


def test_config_bridge_switch_is_independent_from_livingmemory():
    assert ConfigView({}).bridge_enabled() is True
    assert ConfigView({"private_companion_bridge": {"enabled": False}}).bridge_enabled() is False
    assert ConfigView({"enable_memory_companion_bridge": False, "livingmemory_migration": {"enabled": True}}).bridge_enabled() is False
    assert ConfigView({"enable_memory_companion_bridge": True, "livingmemory_migration": {"enabled": False}}).bridge_enabled() is True
    assert ConfigView({"livingmemory_migration": {"enabled": False}}).livingmemory_migration_enabled() is False


def test_bridge_missing_method_and_exception_are_degraded():
    class Missing:
        pass

    class Broken:
        def companion_coordination_status(self):
            raise RuntimeError("boom")

    missing = MemoryCompanionBridge(Missing()).coordination_status()
    broken = MemoryCompanionBridge(Broken()).coordination_status()
    assert missing["state"] == "degraded"
    assert missing["reason"] == "method_missing"
    assert broken["state"] == "degraded"
    assert broken["reason"] == "bridge_exception"


def test_livingmemory_migration_module_and_entrypoint_remain():
    assert (ROOT / "core" / "migration_livingmemory.py").exists()
    main_text = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "import_livingmemory" in main_text
    assert "get_active_bridge" in main_text


def test_schema_exposes_independent_defaults():
    import json

    companion_schema = json.loads(
        (ROOT.parent / "astrbot_plugin_private_companion-main" / "astrbot_plugin_private_companion-main" / "_conf_schema.json").read_text(encoding="utf-8")
    )
    memory_schema = json.loads((ROOT / "_conf_schema.json").read_text(encoding="utf-8"))
    assert companion_schema["external_memory_config"]["items"]["enable_memory_companion_bridge"]["default"] is True
    assert memory_schema["livingmemory_migration"]["items"]["enabled"]["default"] is True
