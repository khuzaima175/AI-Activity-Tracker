import json

from core import demo


def test_demo_data_is_synthetic_and_isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(demo, "DEMO_DIR", tmp_path / "demo")
    folder = demo.generate_demo_data()
    assert folder == tmp_path / "demo"
    today = json.loads((folder / "temp_today.json").read_text(encoding="utf-8"))
    assert today["timeline_blocks"]
    assert len(list((folder / "archive").glob("activity_*.json"))) >= demo.DAYS - 2
    assert list((folder / "reports").glob("report_*.md"))


def test_demo_config_disables_external_services():
    from core.config import load_config

    cfg = demo.apply_demo_config(load_config())
    assert cfg.ai.api_key is None
    assert cfg.web.port == demo.DEMO_PORT
    assert cfg.storage.temp_file_path.parent == demo.DEMO_DIR
    assert not cfg.delivery.resend_api_key and not cfg.delivery.discord_webhook_url
