"""Multi-channel notification and report delivery dispatcher.

Supports:
- Local Markdown File logging
- Discord Webhook with rich embeds
- Telegram Bot messages
- Native Windows 10/11 Desktop Toast notifications
"""

import json
import os
import subprocess
import sys
from typing import Dict, Any, Optional
import requests

# Ensure console supports UTF-8 on Windows
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from core.config import DeliveryConfig
from core.auditor import AuditResult


class DeliveryDispatcher:
    """Dispatches daily audit reports to configured channels."""

    def __init__(self, config: DeliveryConfig):
        self.config = config

    def dispatch(self, result: AuditResult) -> Dict[str, bool]:
        """Send the audit result to all active channels based on output_mode."""
        mode = self.config.output_mode.lower()
        statuses = {}

        # 1. Desktop Toast Notification
        if self.config.enable_desktop_toast and mode in ("all", "windows_toast", "toast", "desktop"):
            statuses["toast"] = self.send_windows_toast(
                title=f"🎯 Daily Audit: Focus Score {result.focus_score}/10",
                message=result.summary_text,
            )

        # 2. Discord Webhook
        if mode in ("all", "discord"):
            if self.config.discord_webhook_url:
                statuses["discord"] = self.send_discord(result)
            else:
                statuses["discord"] = False

        # 3. Telegram Bot
        if mode in ("all", "telegram"):
            if self.config.telegram_bot_token and self.config.telegram_chat_id:
                statuses["telegram"] = self.send_telegram(result)
            else:
                statuses["telegram"] = False

        # 4. Email via Resend
        if mode in ("all", "email"):
            if self.config.resend_api_key and self.config.email_to:
                statuses["email"] = self.send_email(result)
            else:
                statuses["email"] = False

        # 5. Console Summary
        print("\n" + "=" * 60)
        print(f"📊 DAILY AUDIT DISPATCH SUMMARY - {result.date}")
        print(f"Focus Score: {result.focus_score}/10")
        print(f"Saved Report: {result.report_path}")
        for ch, ok in statuses.items():
            print(f"  - Channel [{ch}]: {'✅ Sent' if ok else '⚠️ Skipped / Failed'}")
        print("=" * 60 + "\n")

        return statuses

    def send_windows_toast(self, title: str, message: str) -> bool:
        """Display native Windows 10/11 toast notification."""
        # Try winotify first
        try:
            from winotify import Notification, audio

            toast = Notification(
                app_id="Silent AI Daily Auditor",
                title=title,
                msg=message,
            )
            toast.set_audio(audio.Default, loop=False)
            toast.show()
            return True
        except Exception as e:
            # Fallback to PowerShell balloon / notification
            try:
                ps_script = f"""
                [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
                $template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
                $textNodes = $template.GetElementsByTagName("text")
                $textNodes.Item(0).AppendChild($template.CreateTextNode('{title}')) | Out-Null
                $textNodes.Item(1).AppendChild($template.CreateTextNode('{message}')) | Out-Null
                $notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("Silent AI Daily Auditor")
                $toast = [Windows.UI.Notifications.ToastNotification]::new($template)
                $notifier.Show($toast)
                """
                subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, timeout=5)
                return True
            except Exception as ps_err:
                print(f"[Delivery] Toast notification failed: {e} | Fallback: {ps_err}")
                return False

    def send_discord(self, result: AuditResult) -> bool:
        """Send rich embed to Discord Webhook."""
        url = self.config.discord_webhook_url
        if not url:
            return False

        try:
            # Color based on score
            score_val = 5.0
            try:
                score_val = float(result.focus_score)
            except ValueError:
                pass

            if score_val >= 7.5:
                color = 0x2ECC71  # Emerald green
            elif score_val >= 5.0:
                color = 0xF1C40F  # Gold/Amber
            else:
                color = 0xE74C3C  # Crimson red

            distilled = result.distilled_data
            top_apps = ", ".join(distilled.get("sorted_apps", [])[:5]) or "None"

            # Short snippet of the markdown report for embed description
            desc_lines = []
            for line in result.report_markdown.splitlines()[:15]:
                if line.startswith("#"):
                    continue
                desc_lines.append(line)
            preview_desc = "\n".join(desc_lines).strip()
            if len(preview_desc) > 1500:
                preview_desc = preview_desc[:1500] + "..."

            payload = {
                "username": "AI Daily Auditor",
                "avatar_url": "https://img.icons8.com/fluency/96/artificial-intelligence.png",
                "embeds": [
                    {
                        "title": f"🎯 Executive Daily Focus Audit — {result.date}",
                        "description": preview_desc,
                        "color": color,
                        "fields": [
                            {"name": "Focus Score", "value": f"**{result.focus_score}/10**", "inline": True},
                            {"name": "Active Work", "value": distilled.get("formatted_screen_time", "0m"), "inline": True},
                            {"name": "AFK / Rest", "value": distilled.get("formatted_afk_time", "0m"), "inline": True},
                            {"name": "Top Applications", "value": top_apps, "inline": False},
                        ],
                        "footer": {
                            "text": f"Saved locally to: {result.report_path.name}"
                        }
                    }
                ]
            }

            resp = requests.post(url, json=payload, timeout=10)
            return resp.status_code in (200, 204)
        except Exception as e:
            print(f"[Delivery] Discord webhook error: {e}")
            return False

    def send_telegram(self, result: AuditResult) -> bool:
        """Send message via Telegram Bot API."""
        token = self.config.telegram_bot_token
        chat_id = self.config.telegram_chat_id
        if not token or not chat_id:
            return False

        api_url = f"https://api.telegram.org/bot{token}/sendMessage"

        # Telegram message
        text = (
            f"🎯 *Executive Daily Audit — {result.date}*\n\n"
            f"• *Focus Score:* {result.focus_score}/10\n"
            f"• *Screen Work Time:* {result.distilled_data.get('formatted_screen_time')}\n"
            f"• *AFK / Breaks:* {result.distilled_data.get('formatted_afk_time')}\n\n"
            f"📄 Full report saved: `{result.report_path.name}`"
        )

        try:
            resp = requests.post(api_url, json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}, timeout=10)
            if resp.status_code == 200:
                return True
            # Fallback to plain text if Markdown parsing failed
            resp2 = requests.post(api_url, json={"chat_id": chat_id, "text": text.replace("*", "").replace("`", "")}, timeout=10)
            return resp2.status_code == 200
        except Exception as e:
            print(f"[Delivery] Telegram error: {e}")
            return False

    def _render_email_html(self, markdown_text: str, date_str: str, score: str) -> str:
        """Render a clean, modern HTML email from the Markdown report."""
        try:
            import mistune
            body_html = mistune.html(markdown_text)
        except Exception:
            body_html = f"<pre style='white-space: pre-wrap;'>{markdown_text}</pre>"

        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            background-color: #0F172A;
            color: #E2E8F0;
            margin: 0;
            padding: 24px;
        }}
        .container {{
            max-width: 680px;
            margin: 0 auto;
            background: #1E293B;
            border-radius: 12px;
            padding: 32px;
            border: 1px solid #334155;
            box-shadow: 0 10px 25px rgba(0,0,0,0.3);
        }}
        h1 {{
            color: #F8FAFC;
            font-size: 24px;
            border-bottom: 2px solid #38BDF8;
            padding-bottom: 12px;
            margin-top: 0;
        }}
        h2 {{
            color: #38BDF8;
            font-size: 18px;
            margin-top: 28px;
            border-bottom: 1px solid #334155;
            padding-bottom: 6px;
        }}
        h3 {{
            color: #94A3B8;
            font-size: 15px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 18px 0;
            font-size: 13px;
        }}
        th, td {{
            border: 1px solid #334155;
            padding: 10px 12px;
            text-align: left;
        }}
        th {{
            background-color: #0F172A;
            color: #38BDF8;
            font-weight: 600;
        }}
        tr:nth-child(even) {{
            background-color: #243247;
        }}
        blockquote {{
            border-left: 4px solid #38BDF8;
            padding-left: 14px;
            color: #94A3B8;
            margin: 14px 0;
            font-style: italic;
        }}
        ul, ol {{
            padding-left: 20px;
            line-height: 1.6;
        }}
        li {{
            margin-bottom: 6px;
        }}
        .badge {{
            display: inline-block;
            background: linear-gradient(135deg, #0284C7 0%, #0EA5E9 100%);
            color: white;
            padding: 6px 14px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 13px;
            margin-bottom: 20px;
        }}
        .footer {{
            margin-top: 36px;
            padding-top: 16px;
            border-top: 1px solid #334155;
            font-size: 12px;
            color: #64748B;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="badge">🎯 Focus & Energy Score: {score}/10</div>
        {body_html}
        <div class="footer">
            Sent automatically by The Silent AI Daily Auditor & Life Chronicle • {date_str}
        </div>
    </div>
</body>
</html>"""

    def send_email(self, result: AuditResult) -> bool:
        """Send formatted HTML email report via Resend API."""
        api_key = self.config.resend_api_key
        to_email = self.config.email_to
        if not api_key or not to_email:
            return False

        subject = f"📔 Daily Life Chronicle & Focus Audit — {result.date} ({result.focus_score}/10)"
        html_content = self._render_email_html(result.report_markdown, result.date, result.focus_score)

        # Smart From Address formatting:
        # Resend requires unverified domains to send via onboarding@resend.dev,
        # but allows full custom display name & reply-to personalization!
        raw_from = self.config.email_from
        user_display = os.getenv("REPORT_USER_NAME", "Silent Daily Auditor")
        reply_to = getattr(self.config, "email_reply_to", "") or (raw_from if "@" in raw_from and "@resend.dev" not in raw_from else None)
        if "@resend.dev" in raw_from:
            from_header = raw_from
        else:
            from_header = f"{user_display} <onboarding@resend.dev>"

        # 1. Try official resend package
        try:
            import resend
            resend.api_key = api_key
            resend.Emails.send({
                "from": from_header,
                "to": [to_email],
                "reply_to": reply_to,
                "subject": subject,
                "html": html_content,
            })
            print(f"[Delivery] Email successfully sent to {to_email} via Resend SDK!")
            return True
        except Exception as sdk_err:
            print(f"[Delivery] Resend SDK error: {sdk_err}. Trying REST API fallback...")

        # 2. REST API fallback
        try:
            resp = requests.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": from_header,
                    "to": [to_email],
                    "reply_to": reply_to,
                    "subject": subject,
                    "html": html_content,
                },
                timeout=15,
            )
            if resp.status_code in (200, 201):
                print(f"[Delivery] Email successfully sent to {to_email} via Resend REST API!")
                return True
            else:
                print(f"[Delivery] Resend API error: {resp.status_code} - {resp.text}")
                return False
        except Exception as e:
            print(f"[Delivery] Email dispatch failed: {e}")
            return False
