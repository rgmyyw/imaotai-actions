"""消息推送：Server酱 / PushPlus / Telegram / Bark / 通用 Webhook / 邮件(SMTP)。"""

from __future__ import annotations

import json
import logging
import os
import smtplib
from dataclasses import dataclass
from email.header import Header
from email.mime.text import MIMEText
from email.utils import formataddr

import requests

LOGGER = logging.getLogger("imaotai.notify")


@dataclass
class NotifyChannel:
    name: str
    kind: str
    config: dict[str, str]


class Notifier:
    def __init__(self, channels: list[NotifyChannel], timeout: float = 12.0):
        self.channels = channels
        self.timeout = timeout

    @classmethod
    def from_env(cls) -> Notifier:
        channels: list[NotifyChannel] = []
        sckey = (
            os.getenv("SCKEY", "").strip()
            or os.getenv("SERVERCHAN_SENDKEY", "").strip()
            or os.getenv("IMAOTAI_SCKEY", "").strip()
        )
        if sckey:
            channels.append(NotifyChannel("Server酱", "serverchan", {"sendkey": sckey}))

        pushplus = os.getenv("PUSH_PLUS_TOKEN", "").strip() or os.getenv("IMAOTAI_PUSHPLUS_TOKEN", "").strip()
        if pushplus:
            channels.append(NotifyChannel("PushPlus", "pushplus", {"token": pushplus}))

        telegram_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        telegram_chat = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        if telegram_token and telegram_chat:
            channels.append(
                NotifyChannel("Telegram", "telegram", {"token": telegram_token, "chat_id": telegram_chat})
            )

        bark_url = os.getenv("BARK_URL", "").strip()
        if bark_url:
            channels.append(NotifyChannel("Bark", "bark", {"url": bark_url}))

        webhook = os.getenv("WEBHOOK_URL", "").strip()
        if webhook:
            channels.append(NotifyChannel("Webhook", "webhook", {"url": webhook}))

        smtp_host = os.getenv("SMTP_HOST", "").strip()
        smtp_user = os.getenv("SMTP_USER", "").strip()
        smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
        if smtp_host and smtp_user and smtp_password:
            channels.append(
                NotifyChannel(
                    "邮件",
                    "email",
                    {
                        "host": smtp_host,
                        "port": os.getenv("SMTP_PORT", "465").strip() or "465",
                        "ssl": os.getenv("SMTP_SSL", "1").strip().lower() not in {"0", "false", "no", "off"},
                        "user": smtp_user,
                        "password": smtp_password,
                        "to": os.getenv("SMTP_TO", "").strip() or smtp_user,
                        "from_name": os.getenv("SMTP_FROMNAME", "").strip() or "i茅台自动预约",
                    },
                )
            )
        return cls(channels)

    def send(self, title: str, content: str) -> None:
        if not self.channels:
            LOGGER.info("未配置推送渠道，跳过通知")
            return
        for channel in self.channels:
            try:
                self._send_one(channel, title, content)
                LOGGER.info("推送成功: %s", channel.name)
            except (requests.RequestException, ValueError, KeyError, smtplib.SMTPException, OSError) as exc:
                LOGGER.warning("推送失败 %s: %s", channel.name, exc)

    def _send_one(self, channel: NotifyChannel, title: str, content: str) -> None:
        if channel.kind == "serverchan":
            response = requests.post(
                f"https://sctapi.ftqq.com/{channel.config['sendkey']}.send",
                data={"title": title[:64], "desp": content},
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
            if payload.get("code") not in (0, None):
                raise ValueError(f"Server酱返回 code={payload.get('code')}: {payload.get('message')}")
        elif channel.kind == "pushplus":
            response = requests.post(
                "https://www.pushplus.plus/send",
                json={
                    "token": channel.config["token"],
                    "title": title[:100],
                    "content": content,
                    "template": "markdown",
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
            if payload.get("code") != 200:
                raise ValueError(f"PushPlus返回 code={payload.get('code')}: {payload.get('msg')}")
        elif channel.kind == "telegram":
            response = requests.post(
                f"https://api.telegram.org/bot{channel.config['token']}/sendMessage",
                json={
                    "chat_id": channel.config["chat_id"],
                    "text": f"{title}\n\n{content}",
                    "disable_web_page_preview": True,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
            if not payload.get("ok"):
                raise ValueError(f"Telegram返回: {payload.get('description')}")
        elif channel.kind == "bark":
            base = channel.config["url"].rstrip("/")
            response = requests.post(
                f"{base}/{requests.utils.quote(title, safe='')}/{requests.utils.quote(content[:1200], safe='')}",
                timeout=self.timeout,
            )
            response.raise_for_status()
        elif channel.kind == "webhook":
            response = requests.post(
                channel.config["url"],
                data=json.dumps({"title": title, "content": content}, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                timeout=self.timeout,
            )
            response.raise_for_status()
        elif channel.kind == "email":
            self._send_mail(channel.config, title, content)

    def _send_mail(self, cfg: dict[str, str], title: str, content: str) -> None:
        """纯文本邮件；QQ/163 等邮箱用 SMTP 授权码作密码。"""
        message = MIMEText(content, "plain", "utf-8")
        message["Subject"] = Header(title, "utf-8")
        message["From"] = formataddr((str(Header(cfg["from_name"], "utf-8")), cfg["user"]))
        message["To"] = cfg["to"]
        port = int(cfg["port"])
        if cfg["ssl"]:
            client = smtplib.SMTP_SSL(cfg["host"], port, timeout=self.timeout)
        else:
            client = smtplib.SMTP(cfg["host"], port, timeout=self.timeout)
            client.starttls()
        try:
            client.login(cfg["user"], cfg["password"])
            client.sendmail(cfg["user"], [cfg["to"]], message.as_string())
        finally:
            client.quit()

