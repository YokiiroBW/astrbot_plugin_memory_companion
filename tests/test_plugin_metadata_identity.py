from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_chat_side_display_name_preserves_stable_plugin_identity():
    metadata = (ROOT / "metadata.yaml").read_text(encoding="utf-8")
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    commands = (ROOT / "core" / "commands.py").read_text(encoding="utf-8")
    service = (ROOT / "core" / "service.py").read_text(encoding="utf-8")
    panel = (ROOT / "pages" / "记忆面板" / "index.html").read_text(encoding="utf-8")

    assert "name: astrbot_plugin_memory_companion" in metadata
    assert "display_name: 雪色的记忆插件-聊天侧" in metadata
    assert 'version: 1.6.8' in metadata
    assert 'PLUGIN_VERSION = "1.6.8"' in main
    for source in (commands, service, panel):
        assert "雪色的记忆插件-聊天侧" in source
        assert "我会牢牢记住你" not in source
