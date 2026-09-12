"""Multi-channel notification and report delivery dispatcher.

Supports:
- Local Markdown File logging
- Discord Webhook with rich embeds
- Telegram Bot messages
- Native Windows 10/11 Desktop Toast notifications
"""

import json
import os
import re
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

            work_val = distilled.get("formatted_work_time", distilled.get("formatted_screen_time", "0m"))
            gaming_val = distilled.get("formatted_gaming_time", "0m")
            fields = [
                {"name": "Focus Score", "value": f"**{result.focus_score}/10**", "inline": True},
                {"name": "Deep Work", "value": work_val, "inline": True},
                {"name": "AFK / Rest", "value": distilled.get("formatted_afk_time", "0m"), "inline": True},
            ]
            if distilled.get("gaming_seconds", 0) > 0:
                fields.append({"name": "Gaming", "value": gaming_val, "inline": True})
            fields.append({"name": "Top Applications", "value": top_apps, "inline": False})

            payload = {
                "username": "AI Daily Auditor",
                "avatar_url": "https://img.icons8.com/fluency/96/artificial-intelligence.png",
                "embeds": [
                    {
                        "title": f"🎯 Executive Daily Focus Audit — {result.date}",
                        "description": preview_desc,
                        "color": color,
                        "fields": fields,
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

        work_val = result.distilled_data.get("formatted_work_time", result.distilled_data.get("formatted_screen_time", "0m"))
        gaming_line = ""
        if result.distilled_data.get("gaming_seconds", 0) > 0:
            gaming_line = f"• *Gaming Time:* {result.distilled_data.get('formatted_gaming_time')}\n"

        text = (
            f"🎯 *Executive Daily Audit — {result.date}*\n\n"
            f"• *Focus Score:* {result.focus_score}/10\n"
            f"• *Productive Work:* {work_val}\n"
            f"{gaming_line}"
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

    @staticmethod
    def _inline_email_styles(html_content: str) -> str:
        """Inject robust inline styles into HTML elements for 100% desktop/mobile email client compatibility."""
        replacements = [
            (r"<h1\b[^>]*>", '<h1 style="color: #F8FAFC !important; font-size: 22px; font-weight: 700; border-bottom: 2px solid #38BDF8; padding-bottom: 10px; margin-top: 0; margin-bottom: 18px; font-family: -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif;">'),
            (r"<h2\b[^>]*>", '<h2 style="color: #38BDF8 !important; font-size: 17px; font-weight: 600; border-bottom: 1px solid #334155; padding-bottom: 8px; margin-top: 28px; margin-bottom: 14px; font-family: -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif;">'),
            (r"<h3\b[^>]*>", '<h3 style="color: #94A3B8 !important; font-size: 15px; font-weight: 600; margin-top: 20px; margin-bottom: 8px; font-family: -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif;">'),
            (r"<p\b[^>]*>", '<p style="color: #E2E8F0 !important; font-size: 14px; line-height: 1.65; margin: 12px 0; font-family: -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif;">'),
            (r"<table\b[^>]*>", '<table width="100%" border="0" cellspacing="0" cellpadding="0" style="width: 100% !important; border-collapse: collapse; margin: 18px 0; font-size: 13px; background-color: #162032; border: 1px solid #334155; border-radius: 6px; overflow: hidden; font-family: -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif;" bgcolor="#162032">'),
            (r"<th\b[^>]*>", '<th bgcolor="#0F172A" style="background-color: #0F172A; color: #38BDF8 !important; border: 1px solid #334155; padding: 10px 12px; font-weight: 600; text-align: left; font-size: 13px; font-family: sans-serif;">'),
            (r"<td\b[^>]*>", '<td style="color: #E2E8F0 !important; border: 1px solid #334155; padding: 10px 12px; font-size: 13px; vertical-align: top; font-family: sans-serif;">'),
            (r"<ul\b[^>]*>", '<ul style="color: #E2E8F0 !important; padding-left: 22px; margin: 10px 0; line-height: 1.65; font-family: sans-serif;">'),
            (r"<ol\b[^>]*>", '<ol style="color: #E2E8F0 !important; padding-left: 22px; margin: 10px 0; line-height: 1.65; font-family: sans-serif;">'),
            (r"<li\b[^>]*>", '<li style="color: #E2E8F0 !important; margin-bottom: 6px; font-size: 14px; line-height: 1.6; font-family: sans-serif;">'),
            (r"<blockquote\b[^>]*>", '<blockquote style="border-left: 4px solid #38BDF8; padding: 6px 16px; margin: 14px 0; color: #94A3B8 !important; font-style: italic; background-color: rgba(56, 189, 248, 0.05); font-family: sans-serif;">'),
            (r"<strong\b[^>]*>", '<strong style="color: #FFFFFF !important; font-weight: 600;">'),
            (r"<em\b[^>]*>", '<em style="color: #CBD5E1 !important;">'),
            (r"<code\b[^>]*>", '<code style="background-color: #0F172A; color: #F472B6 !important; padding: 2px 6px; border-radius: 4px; font-size: 12px; font-family: Consolas, monospace;">'),
            (r"<pre\b[^>]*>", '<pre style="background-color: #0F172A; color: #E2E8F0 !important; padding: 14px; border-radius: 8px; overflow-x: auto; font-size: 13px; font-family: Consolas, monospace; border: 1px solid #334155;">'),
            (r"<a\b([^>]*)>", r'<a style="color: #38BDF8 !important; text-decoration: none; font-weight: 500;" \1>'),
            (r"<hr\b[^>]*>", '<hr style="border: 0; height: 1px; background-color: #334155; margin: 24px 0;" />'),
        ]
        styled_html = html_content
        for pattern, repl in replacements:
            styled_html = re.sub(pattern, repl, styled_html)
        return styled_html

    def _render_email_html(self, markdown_text: str, date_str: str, score: str) -> str:
        """Render a clean, modern HTML email with bulletproof inline styles for all clients."""
        try:
            import mistune
            body_html = mistune.html(markdown_text)
        except Exception:
            body_html = f"<pre style='white-space: pre-wrap; color: #E2E8F0;'>{markdown_text}</pre>"

        inlined_body = self._inline_email_styles(body_html)

        return f"""<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN" "http://www.w3.org/TR/xhtml1/DTD/xhtml1-transitional.dtd">
<html xmlns="http://www.w3.org/1999/xhtml">
<head>
    <meta http-equiv="Content-Type" content="text/html; charset=UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
    <title>Daily Chronicle &amp; Executive Focus Audit</title>
    <style type="text/css">
        body {{
            margin: 0 !important;
            padding: 0 !important;
            background-color: #0F172A !important;
            color: #E2E8F0 !important;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif !important;
        }}
        table, td {{
            border-collapse: collapse !important;
        }}
        .dark-card {{
            background-color: #1E293B !important;
        }}
    </style>
</head>
<body style="margin: 0; padding: 0; background-color: #0F172A; color: #E2E8F0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;" bgcolor="#0F172A">
    <!-- Outer Full-Width Wrapper -->
    <table border="0" cellpadding="0" cellspacing="0" width="100%" style="table-layout: fixed; background-color: #0F172A; margin: 0; padding: 24px 0;" bgcolor="#0F172A">
        <tr>
            <td align="center" style="padding: 0 16px; background-color: #0F172A;" bgcolor="#0F172A">
                <!-- Main Container Card -->
                <table border="0" cellpadding="0" cellspacing="0" width="100%" style="max-width: 680px; width: 100%; background-color: #1E293B; border: 1px solid #334155; border-radius: 12px; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.3);" bgcolor="#1E293B">
                    <tr>
                        <td style="padding: 32px 28px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #E2E8F0; font-size: 14px; line-height: 1.6;">
                            
                            <!-- Focus & Energy Score Badge -->
                            <div style="margin-bottom: 22px;">
                                <table border="0" cellpadding="0" cellspacing="0">
                                    <tr>
                                        <td style="background-color: #0284C7; border-radius: 20px; padding: 6px 18px; font-size: 13px; font-weight: bold; color: #FFFFFF; font-family: sans-serif; letter-spacing: 0.3px;" bgcolor="#0284C7">
                                            🎯 Focus &amp; Energy Score: {score}/10
                                        </td>
                                    </tr>
                                </table>
                            </div>

                            <!-- Inlined Report Body Content -->
                            {inlined_body}

                            <!-- Footer -->
                            <table border="0" cellpadding="0" cellspacing="0" width="100%" style="margin-top: 36px; border-top: 1px solid #334155; padding-top: 18px;">
                                <tr>
                                    <td align="center" style="font-size: 12px; color: #94A3B8; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
                                        Sent automatically by The Silent AI Daily Auditor &amp; Life Chronicle • {date_str}
                                    </td>
                                </tr>
                            </table>

                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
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

        plain_text = result.report_markdown

        email_payload = {
            "from": from_header,
            "to": [to_email],
            "subject": subject,
            "html": html_content,
            "text": plain_text,
        }
        if reply_to:
            email_payload["reply_to"] = reply_to

        # 1. Try official resend package
        try:
            import resend
            resend.api_key = api_key
            resend.Emails.send(email_payload)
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
                json=email_payload,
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
