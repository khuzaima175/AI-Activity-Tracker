"""One deterministic category policy for dashboard queries and corrections."""
import re

CATEGORIES = ("Code & Engineering", "Gaming", "Media & Streaming", "Utilities & Downloads",
              "Browsing & Research", "Other / Apps", "Offline / Rest", "Excluded / Unknown")


def categorize_activity(process, title):
    p, t = process.lower(), title.lower()
    if p == "excluded":
        return "Excluded / Unknown"
    if p in ("afk", "system") or "sleep" in t or "away from keyboard" in t:
        return "Offline / Rest"
    if any(k in p for k in ("code", "antigravity", "cursor", "windsurf", "zed", "pycharm", "idea", "devenv", "terminal", "pwsh", "cmd", "bash", "sublime", "warp")):
        return "Code & Engineering"
    if any(k in p for k in ("factorio", "steam", "epicgames", "minecraft", "cyberpunk", "valorant", "riot", "league")) or re.search(r"\b(?:game|factorio|mortal kombat|dodi repack|fitgirl repack|game repack|gameplay|speedrun)\b", t):
        return "Gaming"
    if any(k in t for k in ("youtube", "netflix", "prime video", "vlc", "spotify", "twitch", "disney", "movie", "series", "netmirror")):
        return "Media & Streaming"
    if any(k in p for k in ("fdm", "utorrent", "torrent", "taskmgr", "settings", "applicationframehost", "explorer")):
        return "Utilities & Downloads"
    if any(k in p for k in ("chrome", "firefox", "edge", "brave", "opera", "safari")):
        return "Browsing & Research"
    return "Other / Apps"
