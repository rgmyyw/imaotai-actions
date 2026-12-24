"""通知渠道组装与邮件发送参数测试。"""

from __future__ import annotations

from imaotai.notify import Notifier


def _with_env(monkeypatch, **values: str) -> Notifier:
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    return Notifier.from_env()


def test_email_channel_assembled(monkeypatch):
    notifier = _with_env(
        monkeypatch,
        SMTP_HOST="smtp.qq.com",
        SMTP_USER="a@qq.com",
        SMTP_PASSWORD="authcode",
    )
    assert [c.kind for c in notifier.channels] == ["email"]
    cfg = notifier.channels[0].config
    assert cfg["host"] == "smtp.qq.com"
    assert cfg["port"] == "465"
    assert cfg["ssl"] is True
    assert cfg["to"] == "a@qq.com"  # 默认发给自己
    assert cfg["from_name"] == "i茅台自动预约"  # 默认显示名


def test_email_channel_from_name(monkeypatch):
    notifier = _with_env(
        monkeypatch,
        SMTP_HOST="smtp.qq.com",
        SMTP_USER="a@qq.com",
        SMTP_PASSWORD="authcode",
        SMTP_FROMNAME="自定义发件人",
    )
    assert notifier.channels[0].config["from_name"] == "自定义发件人"


def test_email_channel_custom(monkeypatch):
    notifier = _with_env(
        monkeypatch,
        SMTP_HOST="smtp.exmail.com",
        SMTP_PORT="587",
        SMTP_SSL="false",
        SMTP_USER="b@exmail.com",
        SMTP_PASSWORD="pw",
        SMTP_TO="c@example.com",
    )
    cfg = notifier.channels[0].config
    assert cfg["port"] == "587"
    assert cfg["ssl"] is False
    assert cfg["to"] == "c@example.com"


def test_email_channel_requires_credentials(monkeypatch):
    monkeypatch.delenv("SCKEY", raising=False)
    notifier = _with_env(monkeypatch, SMTP_HOST="smtp.qq.com", SMTP_USER="a@qq.com")
    assert notifier.channels == []


def test_other_channels_unaffected(monkeypatch):
    notifier = _with_env(
        monkeypatch,
        SCKEY="s-key",
        SMTP_HOST="smtp.qq.com",
        SMTP_USER="a@qq.com",
        SMTP_PASSWORD="authcode",
    )
    assert [c.kind for c in notifier.channels] == ["serverchan", "email"]


def test_render_html_structure():
    html = Notifier([])._render_html("## i茅台执行报告 12-24\n\n### 账号7869\n\n- ℹ️ 账号正常\n\n- ⚠️ 今日场次未开放")
    assert "i茅台执行报告" in html
    assert "<h3" in html
    assert "<li" in html
    assert "i茅台自动预约" in html  # 模板品牌头
    assert html.lstrip().startswith("<!doctype html>")
