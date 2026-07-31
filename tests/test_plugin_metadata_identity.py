from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_chat_side_display_name_preserves_stable_plugin_identity():
    metadata = (ROOT / "metadata.yaml").read_text(encoding="utf-8")
    main = (ROOT / "main.py").read_text(encoding="utf-8")

    assert "name: astrbot_plugin_memory_companion" in metadata
    assert "display_name: 雪色的记忆插件-聊天侧" in metadata
    assert 'version: 1.6.7' in metadata
    assert 'PLUGIN_VERSION = "1.6.7"' in main
